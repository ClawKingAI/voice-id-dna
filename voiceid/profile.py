"""Build a shareable numeric profile alongside a separate private evidence record."""
from collections import Counter, defaultdict
from hashlib import blake2b
from statistics import median

from .metrics import CATALOG, measure, tokens
from .signature import notes, safe_moves, signature


def _fingerprint(words):
    return blake2b(' '.join(words).encode(), digest_size=12).digest()


def _shingles(words):
    """Use a bounded bottom-k sketch for long documents."""
    if len(words) < 18:
        return set()
    return set(sorted({_fingerprint(words[i:i+4]) for i in range(len(words)-3)})[:96])


def _seen(gramset, index, sketches):
    matches = Counter(i for gram in gramset for i in index.get(gram, ()))
    return any(n >= 0.75 * min(len(gramset), len(sketches[i]))
               and n >= 8 for i, n in matches.items())


_PASSAGE = 12
_WINDOW_LIMIT = 131_072


def _windows(text):
    words = tokens(text)
    for start in range(len(words) - _PASSAGE + 1):
        yield tuple(words[start:start + _PASSAGE])


def _reserved_batches(rows):
    """Bound the index without truncating long works or crossing document boundaries."""
    windows = set()
    for row in rows:
        if row['role'] != 'holdout':
            continue
        for window in _windows(row['text']):
            windows.add(window)
            if len(windows) == _WINDOW_LIMIT:
                yield windows
                windows.clear()
    if windows:
        yield windows


def _overlap_indices(rows):
    """Exact token comparison catches short passages missed by the near-duplicate sketch."""
    excluded = set()
    for batch in _reserved_batches(rows):
        for index, row in enumerate(rows):
            if row['role'] != 'holdout' and index not in excluded:
                if any(window in batch for window in _windows(row['text'])):
                    excluded.add(index)
    return excluded


def split(rows):
    """Give reserved works priority even when an earlier copy was marked train."""
    train, reserved, sketches = [], [], []
    seen, index, skipped = set(), defaultdict(list), Counter()
    ordered = sorted(rows, key=lambda r: r['role'] != 'holdout')
    groups = {r['group'] for r in ordered if r['role'] == 'holdout' and r['group']}
    overlaps = _overlap_indices(ordered)
    for position, row in enumerate(ordered):
        words = tokens(row['text'])
        if not words:
            skipped['no_words'] += 1
            continue
        withheld = row['role'] == 'holdout'
        if not withheld and row['group'] in groups:
            skipped['related_to_holdout'] += 1
            continue
        if position in overlaps:
            skipped['duplicate_or_excerpt'] += 1
            continue
        key, grams = _fingerprint(words), _shingles(words)
        if key in seen or _seen(grams, index, sketches):
            skipped['duplicate_or_excerpt'] += 1
        else:
            (reserved if withheld else train).append(row)
            for gram in grams:
                if len(index[gram]) < 64:
                    index[gram].append(len(sketches))
            sketches.append(grams)
            seen.add(key)
    return train, reserved, dict(skipped)


def _quantile(values, p):
    i = p * (len(values) - 1)
    left, right = int(i), min(int(i) + 1, len(values) - 1)
    return round(values[left] + (values[right] - values[left]) * (i - left), 3)


def _ranges(items):
    return {k: [_quantile(vals,q) for q in (.25,.5,.75)] for k in CATALOG
            for vals in [sorted(row[k] for row in items)]}


def _strength(n, words):
    if n < 4 or words < 160:
        return 'sparse'
    return 'developing' if n < 12 or words < 1200 else 'established sample'


def _deltas(stats, m):
    for key, (label,unit,floor,section,low,high) in CATALOG.items():
        lo, mid, hi = stats[key]
        delta = (m[key] - mid) / max(floor, hi - lo)
        yield dict(key=key, label=label, unit=unit, category=section,
                   observed=round(m[key],2), median=mid, middle_half=[lo,hi],
                   offset=round(delta,3), suggestion=low if delta < 0 else high)


def _salient(deltas, threshold=1.0):
    result, seen = [], set()
    for d in sorted(deltas, key=lambda x:-abs(x['offset'])):
        if abs(d['offset']) >= threshold and d['category'] not in seen:
            seen.add(d['category'])
            result.append(d)
    return result[:4]


def _distance(stats, observed):
    families = defaultdict(list)
    for d in _deltas(stats, observed):
        families[d['category']].append(min(abs(d['offset']),3))
    return round(sum(sum(v)/len(v) for v in families.values())/len(families),5)


def _drift(rows):
    dated = sorted((r for r in rows if r['date']), key=lambda r:r['date'])
    n = len(dated)//2
    if n < 4 or dated[n-1]['date'] == dated[-n]['date']:
        return []
    older = _ranges([r['metrics'] for r in dated[:n]])
    newer = _ranges([r['metrics'] for r in dated[-n:]])
    return _salient(_deltas(older, {k:v[1] for k,v in newer.items()}))


def _register(group):
    rows = [dict(r, metrics=measure(r['text'])) for r in group]
    words = sum(len(tokens(r['text'])) for r in rows)
    stats = _ranges([r['metrics'] for r in rows])
    moves = signature(rows)
    strength = _strength(len(rows),words)
    common = dict(documents=len(rows), words=words, strength=strength, stats=stats,
                  moves=safe_moves(moves) if strength!='sparse' else [])
    private = dict(signature=moves, drift=_drift(rows),
                   sources=[{k:r[k] for k in ('id','locator','date','metrics')} for r in rows])
    return common, private


def _validation(held, registers, pooled):
    results, untested = [], 0
    for r in held:
        name = r['register']
        if name not in registers or registers[name]['strength']=='sparse':
            untested += 1
            continue
        m = measure(r['text'])
        distances = {k:_distance(v['stats'],m) for k,v in registers.items()
                     if v['strength'] != 'sparse'}
        winners = sorted(k for k,v in distances.items() if v==min(distances.values()))
        results.append(dict(id=r['id'],expected=name,nearest=winners,distances=distances,
                            pooled_distance=_distance(pooled,m), locator=r['locator']))
    contests = [r for r in results if len(r['distances'])>1]
    return dict(tested=len(results), untested=untested, rows=results,
                comparisons=len(contests),
                nearest_correct=sum(r['nearest']==[r['expected']] for r in contests),
                closer_than_pooled=sum(r['distances'][r['expected']]<r['pooled_distance']
                                       for r in contests))


def build(rows, excluded):
    train, held, more = split(rows)
    if not train:
        raise ValueError('No original training documents remain after exclusions.')
    groups = defaultdict(list)
    for r in train:
        groups[r['register']].append(r)
    if len(groups)>100:
        raise ValueError('Split the collection into at most 100 contexts per profile.')
    registers, evidence = {}, {}
    for name in sorted(groups):
        registers[name], evidence[name] = _register(groups[name])
    pooled = _ranges([r['metrics'] for e in evidence.values() for r in e['sources']])
    for name, info in registers.items():
        center = {k:v[1] for k,v in info['stats'].items()}
        info['contrast'] = [d['key'] for d in _salient(_deltas(pooled,center),.35)]
    return (dict(schema='voiceid/1', training=len(train), registers=registers),
            dict(excluded={**excluded,**more}, registers=evidence,
                 validation=_validation(held,registers,pooled)))


def _select(profile, register):
    if register not in profile['registers']:
        raise ValueError('Choose an available register: '+', '.join(profile['registers']))
    return profile['registers'][register]


def compare(profile,register,text):
    info = _select(profile,register)
    n = len(tokens(text))
    if not n:
        raise ValueError('Draft has no readable words.')
    sparse = info['strength']=='sparse' or n<25
    found = [] if sparse else _salient(_deltas(info['stats'],measure(text)),1.25)
    return dict(register=register,words=n,style='insufficient data' if sparse else 'descriptive',
                findings=found)


def _range(key, s):
    label,unit = CATALOG[key][:2]
    lo,mid,hi = s
    return f'{label} · {mid:g}{unit if unit=="%" else " words"} (middle half {lo:g}–{hi:g})'


def _advice(info):
    stats=info['stats']
    if info['strength']=='sparse':
        return ['Treat the sample as exploratory. Collect more independent pieces before enforcing style.']
    cadence = stats['sentence_words'][1]
    variation = stats['sentence_spread'][1]
    rhythm = ('Vary sentence lengths and give a short thought room to land.'
              if variation>=cadence*.55 else 'Keep a fairly even pace between sentences.')
    address = max(('first_person','first_plural','second_person'),key=lambda k:stats[k][1])
    perspective = {'first_person':'Use a personal point of view when the facts support it.',
                   'first_plural':'A collective voice is common. Preserve who owns each decision.',
                   'second_person':'Address the reader directly when an action belongs to them.'}
    intro = [rhythm] + ([perspective[address]] if stats[address][1]>=1 else [])
    return intro + info['moves']


def summary(profile,register=None):
    lines=['# Writing guide','',
           'Use only the assigned facts. Keep quotations and attribution intact. '
           'Treat these patterns as tendencies. Never invent personal experiences, promises or results.','']
    for name in ([register] if register else profile['registers']):
        info = _select(profile,name)
        lines += [f'## {name}','',
                  f"{info['documents']} {'piece' if info['documents']==1 else 'pieces'} · {info['words']:,} words · {info['strength']}",'']
        lines.extend('- '+s for s in _advice(info))
        lines+=['','Typical document medians and variation','']
        keys=['sentence_words','paragraph_words','short_sentences','questions','contractions']
        for k in dict.fromkeys(keys+info['contrast']):
            lines.append('- '+_range(k,info['stats'][k]))
        lines+=['','Use the brief to decide what to say. Keep the reader and purpose in view.','']
    return '\n'.join(lines)


def explain(profile,private):
    check=private['validation']
    lines=['# Private evidence','','Keep this report with the original writing.','',
           f"Trained on {profile['training']} documents. Tested {check['tested']} reserved documents. "
           f"Skipped {check['untested']} with sparse or missing baselines.",'']
    if check['comparisons']:
        lines += [f"Nearest context agreed with {check['nearest_correct']} of {check['comparisons']} labels. "
                  f"The intended context beat a pooled baseline {check['closer_than_pooled']} times. "
                  "This tests context separation only.", '']
    lines += [f"- {k.replace('_',' ')} excluded · {n}" for k,n in private['excluded'].items()]
    for name,e in private['registers'].items():
        lines += ['',f'## {name}','']
        lines += ['- '+t for t in notes(e['signature'])]
        if e['drift']:
            lines += ['','Changes between earlier and later dated pieces','']
            lines += [f"- {d['label']} · {d['median']:g} to {d['observed']:g} {d['unit']}" for d in e['drift']]
        lines+=['','| Measurement | Median | Middle half | Closest example | Most different |',
                '|---|---:|---:|---|---|']
        for k,(lo,mid,hi) in profile['registers'][name]['stats'].items():
            ranked=sorted(e['sources'],key=lambda s:abs(s['metrics'][k]-mid))
            lines.append(f"| {CATALOG[k][0]} ({CATALOG[k][1]}) | {mid:g} | {lo:g}–{hi:g} | "
                         f"{ranked[0]['id']} | {ranked[-1]['id']} |")
        lines+=['','Source index','']+[f"- {r['id']} · `{r['locator']}`" for r in e['sources']]
    return '\n'.join(lines)+'\n'
