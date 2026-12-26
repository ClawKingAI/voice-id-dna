"""Voice ID DNA command interface. No network or model calls."""
import argparse
import json
import math
import os
from pathlib import Path
import sys

from . import feedback, fidelity, ingest, profile, schedule, weekly
from .metrics import CATALOG


def _arguments(argv):
    p=argparse.ArgumentParser(prog='voiceid',description='Study writing. Review drafts. Learn from approved edits.')
    sub=p.add_subparsers(dest='action',required=True)
    titles={'demo':'Try the fictional studio','build':'Make a local profile','check':'Review a draft',
            'skill':'Export a private writing skill for an agent',
            'brief':'Create a writing brief','learn':'Propose preferences from edit pairs',
            'correct':'Save one correction','weekly':'Run a learning cycle','review':'Vote on every proposed change',
            'desk':'Open the interactive editor','rollback':'Revert the last approval',
            'schedule':'Generate a local launchd or cron plan'}
    for name,title in titles.items():
        q=sub.add_parser(name,help=title,description=title)
        if name in ('build','learn'):
            q.add_argument('input',type=Path)
        if name=='skill':
            q.add_argument('profile',type=Path)
            q.add_argument('--home',type=Path,help='Include approved wording from this review desk')
        if name in ('check','brief'):
            q.add_argument('profile',type=Path)
            g=q.add_mutually_exclusive_group()
            g.add_argument('--policy',type=Path)
            g.add_argument('--home',type=Path)
            q.add_argument('--brief',type=Path)
        if name=='check':
            q.add_argument('draft',type=Path)
        if name=='build':
            q.add_argument('--author',default='')
            q.add_argument('--speaker',default='')
        if name in ('correct','weekly','desk','review','rollback','schedule'):
            q.add_argument('home',type=Path)
        if name not in ('demo','review','rollback'):
            q.add_argument('--register',default='general')
        if name in ('demo','build','schedule','learn','brief','skill'):
            q.add_argument('--out',type=Path,required=name not in ('demo','brief'),
                           default=Path('private/demo') if name=='demo' else None)
        _special(q,name)
    return p.parse_args(argv)


def _special(q,name):
    if name=='correct':
        for side in ('--before','--after'):
            q.add_argument(side,required=True,type=Path)
    if name=='review':
        q.add_argument('candidate')
        for vote in ('--accept','--reject'):
            q.add_argument(vote,action='append',default=[])
    if name=='schedule':
        q.add_argument('--day',default='monday')
        q.add_argument('--hour',type=int,default=9)
        q.add_argument('--format',choices=('plist','cron'),default='plist')


def _read(path):
    if path.is_symlink() or not path.is_file() or path.stat().st_size>8*1024*1024:
        raise ValueError('Choose a regular text file up to 8 MiB.')
    return path.read_text(encoding='utf-8-sig')


def _write(path, data):
    path.parent.mkdir(parents=True,exist_ok=True,mode=0o700)
    fd=os.open(path,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
    with os.fdopen(fd,'w',encoding='utf-8') as f:
        f.write(data if isinstance(data,str) else json.dumps(data,ensure_ascii=False,indent=2)+'\n')


def _build(path,out,**kw):
    if path.is_dir() and out.resolve().is_relative_to(path.resolve()):
        raise ValueError('Keep generated profiles outside the source folder.')
    public, private=profile.build(*ingest.load(path,**kw))
    out.mkdir(parents=True,exist_ok=False,mode=0o700)
    _write(out/'profile.json',public)
    _write(out/'voice.md',profile.summary(public))
    _write(out/'evidence.json',private)
    _write(out/'evidence.md',profile.explain(public,private))
    check=private['validation']
    return dict(training=public['training'],registers=list(public['registers']),
                excluded=private['excluded'],validation={k:v for k,v in check.items() if k!='rows'})


def _load(path):
    data=json.loads(_read(path/'profile.json' if path.is_dir() else path))
    if not isinstance(data,dict) or data.get('schema')!='voiceid/1' or not isinstance(data.get('registers'),dict):
        raise ValueError('Select a Voice ID DNA profile, version 1.')
    for name,s in data['registers'].items():
        feedback._register(name)
        if not isinstance(s,dict) or not all(type(s[k]) is int and s[k]>0 for k in ['documents','words']):
            raise ValueError('Invalid profile counts.')
        if (not isinstance(s['stats'],dict) or not isinstance(s['contrast'],list)
                or not all(isinstance(k,str) and k in CATALOG for k in s['contrast'])):
            raise ValueError('Invalid structure in profile statistics.')
        if s['strength']!=profile._strength(s['documents'],s['words']) or set(s['stats'])!=set(CATALOG):
            raise ValueError('Invalid profile measurements.')
        for triple in s['stats'].values():
            if (not isinstance(triple,list) or len(triple)!=3 or
                not all(type(x) in (float,int) and math.isfinite(x) and 0<=x<=1e7 for x in triple) or
                sorted(triple)!=triple):
                raise ValueError('Invalid profile ranges.')
        if not isinstance(s['moves'],list) or any(not isinstance(x,str) or not x.isprintable() for x in s['moves']):
            raise ValueError('Invalid profile guidance.')
    return data


def _inspect(a):
    model=_load(a.profile)
    policy=weekly.active(a.home) if a.home else json.loads(_read(a.policy)) if a.policy else None
    directions=feedback.approved_guidance(policy,a.register) if policy is not None else []
    brief=fidelity.load_brief(a.brief) if a.brief else None
    if a.action=='brief':
        content=profile.summary(model,a.register)
        if directions:
            content+='\n## Owner preferences\n\n'+'\n'.join('- '+s for s in directions)+'\n'
        if brief:
            content+='\n'+fidelity.prompt_block(brief)+'\n'
        if a.out:
            _write(a.out,content)
        else:
            print(content)
        return 0
    text=_read(a.draft)
    edits=feedback.check_rules(policy,text,a.register) if policy else []
    if brief:
        edits=fidelity.unprotected_edits(text,brief,edits)
    facts=fidelity.fidelity(text,brief) if brief else []
    report=profile.compare(model,a.register,text)
    print(json.dumps({**report,'brief_supplied':bool(brief),'fidelity':facts,
                      'edits':edits},indent=2,ensure_ascii=False))
    return int(bool(facts or edits))


def _demo(out):
    examples=Path(__file__).resolve().parent.parent/'examples'
    out.mkdir(parents=True,exist_ok=False,mode=0o700)
    report=_build(examples/'studio.jsonl',out/'studio')
    v=report['validation']
    print('Voice ID DNA  /  Fictional pottery studio\n')
    print(f"{report['training']} pieces across {len(report['registers'])} contexts. "
          f"{v['tested']} held back for evaluation.")
    print(f"Nearest context agreed with {v['nearest_correct']} of {v['comparisons']} labels. "
          f"{v['closer_than_pooled']} beat the pooled baseline.\n")
    print('Customer pickup notice')
    brief=fidelity.load_brief(examples/'brief.json')
    for item in fidelity.fidelity(_read(examples/'draft.txt'),brief):
        print(f"  {item['severity'].upper()}  {item['message']}")
    home=out/'desk'
    home.mkdir(mode=0o700)
    _write(home/'edits.jsonl',_read(examples/'edits.jsonl'))
    result=weekly.run(home,'customer')
    print('\nProposed changes for human review')
    for r in result['rules']:
        print(f"  {r['support']} edits  {r['phrase']}  /  {r['replacement'] or 'remove'}")
    print('\nNo preference has been activated. Open the desk with')
    import shlex
    print('python3 -m voiceid desk '+shlex.quote(str(home))+' --register customer')


def _dispatch(a):
    if a.action=='skill':
        from .skill_export import export
        return export(a.profile,a.register,a.out,a.home)
    if a.action=='build':
        return _build(a.input,a.out,register=a.register,author=a.author,speaker=a.speaker)
    if a.action=='learn':
        result=feedback.learn(a.input,a.register)
        _write(a.out,result)
        return dict(suggestions=len(result['rules']),counts=result['counts'])
    if a.action=='schedule':
        plan=schedule.plan(a.home,a.register,a.day,a.hour)
        _write(a.out,plan[a.format])
        return dict(label=plan['label'],installed=False)
    if a.action=='weekly':
        return weekly.run(a.home,a.register)
    if a.action=='correct':
        return weekly.correct(a.home,a.register,_read(a.before),_read(a.after))
    if a.action=='rollback':
        return weekly.rollback(a.home)
    if a.action=='review':
        votes={**dict.fromkeys(a.accept,True),**dict.fromkeys(a.reject,False)}
        if len(votes)!=len(a.accept)+len(a.reject):
            raise ValueError('Vote exactly once per rule.')
        return weekly.review(a.home,a.candidate,votes)
    if a.action=='desk':
        from .desk import open_desk
        return open_desk(a.home,a.register)
    return _demo(a.out)


def main(argv=None):
    args=_arguments(argv)
    try:
        if args.action in ('brief','check'):
            return _inspect(args)
        result=_dispatch(args)
        if result is not None:
            print(json.dumps(result,indent=2,ensure_ascii=False))
        return 0
    except FileExistsError:
        message='Output exists. Select another name to preserve it.'
    except (OSError,UnicodeError):
        message='Cannot read or write the requested file. Check the path, UTF-8 and permissions.'
    except (KeyError,TypeError,RecursionError,OverflowError,json.JSONDecodeError):
        message='Invalid structure. Check the input and profile schema.'
    except ValueError as error:
        message=str(error)
    print('voiceid: '+message,file=sys.stderr)
    return 2
