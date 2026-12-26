// Server assigns the letters, stores the key and counts word changes.
const sides = ['A', 'B'];
const publication = {as_is: 'As is', edited: 'After edits', no: 'No'};
const picks = {A: 'Draft A', B: 'Draft B', tie: 'Equally good', neither: 'Neither'};
const errorBox = '<p class="ab-error" role="alert" tabindex="-1"></p>';
const duration = ms => ms === 0 ? '0 s' : ms < 100 ? '< 0.1 s' : `${(ms / 1000).toFixed(1)} s`;
const count = (n, unit) => `${n} ${unit}${n === 1 ? '' : 's'}`;
let selectedId = null;

function options(name, choices) {
  return `<div class="ab-options">${Object.entries(choices).map(([value, label]) =>
    `<label><input type="radio" name="${name}" value="${value}" required><span>${label}</span></label>`
  ).join('')}</div>`;
}

function queue(ctx, item) {
  const {can, esc, state: {trials}} = ctx;
  if (!item && !can('compare')) return '';
  const choices = trials.items.map(t => {
    const label = t.kind === 'sample' ? 'Fictional sample' : t.brief;
    const status = t.result ? 'Reviewed' : 'Open';
    const stamp = new Date(t.created).toLocaleDateString(undefined, {month: 'short', day: 'numeric'});
    return `<option value="${t.id}" ${t.id === item?.id ? 'selected' : ''}>${status} · ${stamp} · ${esc(label.slice(0, 54))}</option>`;
  });
  return `<div class="ab-row ab-tools">
    ${choices.length ? `<div class="ab-queue">
      <label for="ab-switch">${trials.voting} open · ${trials.reviewed} reviewed</label>
      <select id="ab-switch">${item ? '' : '<option value="">Choose a comparison</option>'}${choices.join('')}</select>
    </div>` : '<p>Test two drafts against the same brief. Reveal their names after you vote.</p>'}
    ${can('compare') ? `<div class="ab-actions">
      <button class="btn" type="button" id="ab-sample">Try fictional sample</button>
      ${item ? '<button class="btn primary" type="button" id="ab-new">New comparison</button>' : ''}
    </div>` : ''}
  </div>`;
}

function createView({state, can}) {
  if (!can('compare')) return `<section class="ab-block panel">
    <h2>No drafts to review here yet</h2><p>Return when a teammate adds a pair for this audience.</p></section>`;
  return `<form class="panel ab-block ab-setup" autocomplete="off" spellcheck="false">
    <h2>Set up a comparison</h2>
    <p>${state.demo ? 'Use fictional text in this demo. ' : ''}Anyone with access to this audience can read the brief and drafts.
      Remove identifying details. Your own vote stays separate.</p>
    <label for="ab-brief">Shared brief</label>
    <textarea name="brief" id="ab-brief" rows="2" maxlength="1500" required
      placeholder="Who will read this? Include the facts and what you want the reader to do."></textarea>
    <fieldset class="ab-mode">
      <legend>Which versions do you want to test?</legend>
      <div class="ab-options">
        <label><input type="radio" name="kind" value="custom" checked><span>Two drafts</span></label>
        <label><input type="radio" name="kind" value="policy"><span>Original vs. approved edits</span></label>
      </div>
    </fieldset>
    <fieldset class="ab-columns" data-mode="custom">${[1,2].map(n => `<div>
      <label for="ab-name-${n}">Version ${n} name</label>
      <input type="text" name="name${n}" id="ab-name-${n}" maxlength="64" value="${n === 1 ? 'Original' : 'Revision'}" required>
      <label for="ab-copy-${n}">Version ${n} text</label>
      <textarea name="copy${n}" id="ab-copy-${n}" maxlength="12000" rows="6" required placeholder="Paste the draft without its name."></textarea>
    </div>`).join('')}</fieldset>
    <fieldset data-mode="policy" disabled hidden>
      <label for="ab-original">Original draft</label>
      <textarea id="ab-original" name="original" maxlength="12000" rows="6" required></textarea>
      <p>${state.active?.length ? 'Studio applies the approved edits for this audience to a copy.'
        : 'This audience has no approved edits yet. Approve a suggestion first or use Two drafts.'}</p>
    </fieldset>
    ${errorBox}
    <footer class="ab-row"><small>Up to 1,500 words and punctuation marks per version.</small>
      <button class="btn primary" type="submit">Shuffle drafts</button></footer>
  </form>`;
}

function brief(item, {esc, state}) {
  const label = item.kind === 'sample' ? 'Fictional sample' : state.demo ? 'Demo comparison' : 'Shared brief';
  const note = item.kind === 'sample' || state.demo ? 'Practice only. Excluded from reviewer totals.'
    : item.self ? 'You prepared this pair. Your vote is recorded separately.' : '';
  return `<header class="ab-brief" tabindex="-1">
    <div class="ab-row"><strong class="eyebrow">${label}</strong>${note ? `<small>${note}</small>` : ''}</div>
    <p dir="auto">${esc(item.brief)}</p>
  </header>`;
}

function editor(side) {
  return `<section class="panel ab-block ab-sheet" aria-labelledby="ab-letter-${side}">
    <div class="ab-row"><h2 id="ab-letter-${side}">Draft ${side}</h2>
      <button class="btn ab-restore" type="button" data-restore="${side}" disabled>Restore text</button>
    </div>
    <textarea aria-label="Edit draft ${side}" name="text${side}" rows="8" dir="auto" maxlength="12000" required></textarea>
    <fieldset><legend>Would you publish draft ${side}?</legend>${options('publish' + side, publication)}</fieldset>
  </section>`;
}

function ballot(item, ctx) {
  const independent = !item.self && !ctx.state.demo && item.kind !== 'sample';
  return `<form class="ab-vote" autocomplete="off" spellcheck="false">
    <p class="ab-instructions">Edit each draft until you would publish it, leave it as is, or choose No.
    Time in each text box is measured separately.</p>
    <div class="ab-columns">${sides.map(editor).join('')}</div>
    <section class="panel ab-block ab-decision">
      <fieldset><legend>Which version would you actually use?</legend>${options('pick', picks)}</fieldset>
      <label for="ab-reason">What made the difference?</label>
      <textarea name="reason" id="ab-reason" rows="2" maxlength="2000" required
        placeholder="Point to a phrase, a missing fact or an edit you needed to make."></textarea>
      ${independent ? `<label class="ab-check"><input type="checkbox" name="familiar">
        I recognize a draft or helped write it. Keep my vote separate.</label>` : ''}
      ${errorBox}
      <footer class="ab-row"><small>One vote per sign-in identity. Your vote is final.</small>
        <button type="submit" class="btn accent">Save vote and reveal</button></footer>
    </section>
  </form>`;
}

function scorecard(item, side, esc) {
  const {result} = item, review = result.reviews[side], original = item.drafts[side];
  const chosen = result.pick === side, changed = review.text !== original;
  return `<section class="panel ab-block ab-sheet">
    <div class="ab-row"><strong class="eyebrow">Draft ${side}</strong>
      <strong class="ab-answer${chosen ? ' ab-chosen' : ''}">${publication[review.publish]}</strong></div>
    <h2>${esc(result.names[side])}</h2>
    <div class="ab-effort">
      <div><b>${review.changed}</b><small>Words changed</small></div>
      <div><b>${duration(review.ms)}</b><small>Time in text box, including reading</small></div>
    </div>
    <small>${review.added} added · ${review.replaced} replaced · ${review.removed} removed</small>
    <p class="ab-copy" dir="auto">${esc(review.text)}</p>
    ${changed ? `<details><summary>Show unedited draft ${side}</summary>
      <p class="ab-copy" dir="auto">${esc(original)}</p></details>` : ''}
  </section>`;
}

function tally({stats, names}, esc) {
  if (!stats.votes) return `<p>No independent votes yet. A teammate can review this pair under a separate sign-in.</p>`;
  return `<h3>${count(stats.votes, 'independent vote')}</h3>
    <div class="ab-columns">${sides.map(key => {
      const value = stats[key];
      return `<div><strong>${esc(names[key])} · ${count(value.picks, 'pick')}</strong>
        <p>${value.as_is} as is · ${value.edited} after edits · ${value.no} no</p>
        <small>Median effort · ${count(value.median_words, 'word')} changed · ${duration(value.median_ms)}</small>
      </div>`;
    }).join('')}</div>
    <p>Equally good ${stats.tie} · Neither ${stats.neither}</p>`;
}

function reveal(item, {esc, state}) {
  const r = item.result, picked = r.names[r.pick];
  const practice = item.kind === 'sample' || state.demo;
  return `<section class="ab-result">
    <div class="ab-row"><h2 tabindex="-1">${picked ? `You chose ${esc(picked)}` : picks[r.pick]}</h2>
      <small>Vote saved · ${new Date(r.recorded).toLocaleDateString()}</small></div>
    <p class="ab-reason" dir="auto">${esc(r.reason)}</p>
    <div class="ab-columns">${sides.map(side => scorecard(item, side, esc)).join('')}</div>
    ${practice ? '' : `<section class="panel ab-block ab-tally">
      ${r.familiar && !item.self ? '<p>You recognized this writing. Your vote is separate.</p>' : ''}
      ${tally(r, esc)}
      <small>Totals exclude the person who prepared this comparison and anyone who recognized the writing.</small>
    </section>`}
    <p>Word counts omit punctuation and spacing. Time includes reading while the text box had focus.
    These edits stay in the comparison and do not change your voice profile.</p>
  </section>`;
}

export function workspace(ctx, id) {
  const item = ctx.state.trials.items.find(t => t.id === id);
  return `<div class="ab">
    ${queue(ctx, item)}
    <p class="ab-error ab-global" role="alert" tabindex="-1"></p>
    ${item ? brief(item, ctx) + (item.result ? reveal(item, ctx) : ballot(item, ctx)) : createView(ctx)}
  </div>`;
}

// This is focus time, not keystroke tracking. Blur and background tabs pause it.
function watch(field) {
  let total = 0, start = null;
  function stop() {
    if (start !== null) total += performance.now() - start;
    start = null;
  }
  function resume() {
    if (document.hidden || !document.hasFocus()) stop();
    else if (document.activeElement === field && start === null) start = performance.now();
  }
  field.addEventListener('focus', () => {
    resume();
    const session = new AbortController();
    const options = {signal: session.signal};
    document.addEventListener('visibilitychange', resume, options);
    window.addEventListener('focus', resume, options);
    window.addEventListener('blur', stop, options);
    field.addEventListener('blur', () => { stop(); session.abort(); }, {once: true});
  });
  return () => Math.round(total + (start === null ? 0 : performance.now() - start));
}

function bindEditor(form, item, side) {
  const field = form.elements['text' + side], original = item.drafts[side];
  const choices = form.elements['publish' + side];
  const restore = form.querySelector(`[data-restore="${side}"]`);
  const elapsed = watch(field);
  field.value = original;
  field.addEventListener('input', () => {
    restore.disabled = field.value === original;
    const incompatible = restore.disabled ? 'edited' : 'as_is';
    for (const choice of choices) {
      if (choice.value === incompatible) choice.checked = false;
    }
  });
  restore.addEventListener('click', () => {
    field.value = original;
    restore.disabled = true;
    for (const choice of choices) choice.checked = false;
    field.focus();
  });
  for (const choice of choices) {
    choice.addEventListener('change', () => { if (choices.value === 'edited') field.focus(); });
  }
  return () => ({text: field.value, ms: elapsed(), publish: choices.value});
}

function setup(form, ctx, save) {
  const fields = form.elements;
  form.addEventListener('change', ev => {
    if (ev.target.name !== 'kind') return;
    for (const panel of form.querySelectorAll('[data-mode]')) {
      panel.disabled = panel.hidden = panel.dataset.mode !== fields.kind.value;
    }
    form.querySelector('button[type=submit]').disabled = fields.kind.value === 'policy' && !ctx.state.active?.length;
    form.querySelector('.ab-error').textContent = '';
  });
  form.addEventListener('submit', ev => {
    ev.preventDefault();
    const kind = fields.kind.value;
    const pair = kind === 'policy' ? {original: fields.original.value}
      : {names: [fields.name1.value, fields.name2.value], drafts: [fields.copy1.value, fields.copy2.value]};
    save('compare', {kind, brief: fields.brief.value, ...pair}, form);
  });
}

function bindVote(form, item, save) {
  const read = sides.map(side => bindEditor(form, item, side));
  form.addEventListener('submit', event => {
    event.preventDefault();
    const fields = form.elements;
    save('vote', {id: item.id, pick: fields.pick.value, reason: fields.reason.value,
      familiar: !!fields.familiar?.checked, reviews: {A: read[0](), B: read[1]()}}, form);
  });
}

function saveHandler(root, ctx) {
  let busy = false;
  return async (op, payload, section) => {
    if (busy) return;
    busy = true;
    const error = section.querySelector('.ab-error');
    const enabled = [...root.querySelectorAll('button:enabled, input:enabled, select:enabled, textarea:enabled')];
    enabled.forEach(el => { el.disabled = true; });
    error.textContent = '';
    let confirmed = false;
    try {
      const response = await ctx.api(op, payload);
      confirmed = true;
      selectedId = response.id;
      if (!root.isConnected) return;
      await ctx.refresh();
      const anchor = document.querySelector(op === 'vote' ? '.ab-result h2' : '.ab-brief');
      anchor?.focus({preventScroll: true});
      anchor?.scrollIntoView({block: 'center'});
    } catch (e) {
      error.textContent = confirmed ? 'Saved. Reload this page to see the result.' : e.message || 'Check your entries and try again.';
      error.focus();
    } finally {
      if (!confirmed) enabled.forEach(el => { el.disabled = false; });
      busy = false;
    }
  };
}

export function render(root, ctx) {
  const items = ctx.state.trials.items;
  const initial = items.find(t => t.id === selectedId) ?? items.find(t => !t.result) ?? items[0];
  const save = saveHandler(root, ctx);
  function show(id) {
    selectedId = id;
    root.innerHTML = workspace(ctx, id);
    const area = root.querySelector('.ab');
    area.querySelector('#ab-new')?.addEventListener('click', () => show(null));
    area.querySelector('#ab-switch')?.addEventListener('change', e => show(e.target.value || null));
    area.querySelector('#ab-sample')?.addEventListener('click', () => save('compare', {kind: 'sample'}, area));
    const form = area.querySelector('form');
    if (form?.classList.contains('ab-setup')) setup(form, ctx, save);
    if (form?.classList.contains('ab-vote')) bindVote(form, items.find(t => t.id === id), save);
  }
  show(initial?.id ?? null);
}
