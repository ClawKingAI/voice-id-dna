#!/usr/bin/env python3
"""Validate a repository against the ClawKingAI agent-ready standard."""
import argparse, hashlib, json, os, re, sys
from pathlib import Path, PurePosixPath
from urllib.parse import unquote, urlsplit

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import convert

ORCHESTRATION_SHA256="4bb7bc417ca209358ce72e4bb48df3b64a176746261d9ba90e4e7a20a36e7176"
SECTIONS=["Table of Contents","What It Is","How It Works","What's Included","Getting Started",
"Compatibility","Commercial Services and Pro Version","Six-Skill Orchestration","Safety and Fact Rules","License"]
HARNESSES=["Claude Code","Codex CLI","Codex app","Cursor","Gemini CLI","Antigravity","Hermes","OpenClaw","OpenCode","Any agent"]
MANIFESTS=["agent-ready.json","plugin.json",".claude-plugin/plugin.json",".claude-plugin/marketplace.json",
".codex-plugin/plugin.json",".agents/plugins/marketplace.json",".cursor-plugin/plugin.json",
"gemini-extension.json",".antigravity-plugin/plugin.json","opencode.json"]
POINTERS=["CLAUDE.md","GEMINI.md",".cursor/rules/agent-ready.mdc",".github/copilot-instructions.md",
".windsurf/rules/agent-ready.md",".clinerules/agent-ready.md",".continue/rules/agent-ready.md",
".roo/rules/agent-ready.md","CONVENTIONS.md"]
REQUIRED=["README.md","AGENTS.md","ORCHESTRATION.md",*MANIFESTS,*POINTERS,
"adapters/README.md","adapters/codex/AGENTS.md","adapters/hermes/plugin/plugin.yaml",
"adapters/hermes/plugin/__init__.py","adapters/openclaw/AGENTS.md",
"scripts/agent-ready/convert.sh","scripts/agent-ready/convert.py",
"scripts/agent-ready/install.sh","scripts/agent-ready/install.py",
"scripts/agent-ready/check_standard.py","scripts/agent-ready/test_agent_ready.py",
convert.STATE]

REVIEW_PATTERNS=[
 ("rating",re.compile(r"(?:[★⭐]{3,5})|(?:\b[0-5](?:\.\d+)?\s*(?:/\s*5\b|out of\s+5\b|-\s*stars?\b|\s+stars?\b))",re.I)),
 ("testimonial",re.compile(r"^\s*(?:#{1,6}\s*|\*\*)?(?:testimonials?|customer reviews?|customer testimonials?|what (?:our )?(?:customers|clients|users) say)\b",re.I)),
 ("quoted review",re.compile(r"\b(?:customer|client|user)\s+(?:review|testimonial)\s*:",re.I)),
 ("user count",re.compile(r"\b(?:trusted|used|loved)\s+by\s+(?:over\s+|more than\s+)?[\d,.]+(?:\s*[kKmM]\+?|\+)?\s+(?:[A-Za-z]+\s+)?(?:users|customers|clients|businesses|people|developers|teams|companies)\b",re.I)),
 ("user count",re.compile(r"\b[\d,]+(?:\.\d+)?\s*[kKmM]?\+?\s+(?:happy\s+)?(?:users|customers|clients)\b",re.I)),
 ("award",re.compile(r"\baward[- ]winning\b|\bwinner of\b|\bfeatured in\b",re.I)),
]
ALLOWED_BLANK=re.compile(r"\[BLANK:\s*ask David:\s*[^\]]+\]")
ANY_BLANK=re.compile(r"\[BLANK:[^\]]*\]")

def strip_code(text):
    out=[]; fence=None
    for n,line in enumerate(text.splitlines(),1):
        m=re.match(r"^\s{0,3}("+chr(96)*3+r"|~~~+)",line)
        if m:
            token=m.group(1)[0]
            if fence is None: fence=token
            elif fence==token: fence=None
            continue
        if fence is None:
            out.append((n,line))
    return out

def slug(s):
    s=re.sub(r"<[^>]+>","",s).strip().lower()
    s=re.sub(r"\[([^\]]+)\]\([^)]*\)",r"\1",s)
    return re.sub(r"[^\w\- ]","",s).replace(" ","-")

def exact_exists(root,path):
    try:
        rel=path.relative_to(root)
    except ValueError:
        return False
    cur=root
    for part in rel.parts:
        if part in ("","."): continue
        if part=="..":
            cur=cur.parent
            continue
        try:
            if part not in os.listdir(cur): return False
        except OSError:
            return False
        cur=cur/part
    return cur.exists()

def validate(root,allow_template=False,strict=False):
    root=Path(root).resolve()
    errors=[]; warnings=[]
    def err(file,msg): errors.append(f"{file}: {msg}")
    def read(file):
        try: return (root/file).read_text(encoding="utf-8")
        except (OSError,UnicodeError) as e:
            err(file,f"cannot read file ({e})"); return ""

    if not root.is_dir():
        return [f"{root}: repository folder does not exist"],[]
    for f in REQUIRED:
        if not exact_exists(root,root/f):
            err(f,"required file missing")

    data={}
    json_files=set(MANIFESTS)
    if (root/"adapters").is_dir():
        json_files.update(p.relative_to(root).as_posix() for p in (root/"adapters").rglob("*.json"))
    if (root/convert.STATE).exists(): json_files.add(convert.STATE)
    for f in sorted(json_files):
        if not (root/f).is_file(): continue
        try:
            obj=json.loads(read(f))
            if not isinstance(obj,dict): raise ValueError("expected a JSON object")
            data[f]=obj
        except ValueError as e:
            err(f,f"invalid JSON: {e}")

    def check_path(file,value,base=None,kind=None):
        if not isinstance(value,str):
            err(file,f"path must be a string, got {type(value).__name__}"); return
        if not value or value.startswith("#"): return
        if re.match(r"^[a-zA-Z][a-zA-Z0-9+.-]*:",value) or value.startswith("//"):
            return
        raw=unquote(value.split("#",1)[0].split("?",1)[0])
        if not raw: return
        if "[BLANK:" in raw: return
        if raw.startswith("/"):
            err(file,f"absolute local path is not portable: {value}"); return
        base=root if base is None else base
        target=Path(os.path.normpath(str(base/raw)))
        if target!=root and root not in target.parents:
            err(file,f"path escapes repository: {value}"); return
        if not exact_exists(root,target):
            err(file,f"referenced path does not exist: {value}"); return
        if kind=="dir" and not target.is_dir():
            err(file,f"expected a directory: {value}")
        if kind=="file" and not target.is_file():
            err(file,f"expected a file: {value}")

    def paths(file,value,base=None,kind=None):
        if isinstance(value,list):
            for v in value: paths(file,v,base,kind)
        elif isinstance(value,str):
            check_path(file,value,base,kind)

    cfg=data.get("agent-ready.json",{})
    for f in MANIFESTS:
        if f not in data or f=="agent-ready.json": continue
        d=data[f]
        if f!="opencode.json":
            if not isinstance(d.get("name"),str) or not d["name"].strip():
                err(f,"manifest needs a name")
            elif not allow_template and "[BLANK:" not in d["name"] and not re.fullmatch(r"[a-z0-9][a-z0-9.-]*",d["name"]):
                err(f,f"invalid manifest name: {d['name']}")
        for key in ("skills","commands","agents","rules","hooks","logo","contextFileName"):
            if key in d:
                value=d[key]
                if key=="hooks" and isinstance(value,dict): continue
                paths(f,value,kind="dir" if key=="skills" else None)
        if f in ("plugin.json",".claude-plugin/plugin.json",".codex-plugin/plugin.json",".cursor-plugin/plugin.json",".antigravity-plugin/plugin.json",
                 "gemini-extension.json"):
            if cfg.get("name") and d.get("name")!=cfg.get("name"):
                err(f,"plugin name differs from agent-ready.json")
        if "plugins" in d or f.endswith("marketplace.json"):
            entries=d.get("plugins")
            if not isinstance(entries,list) or not entries:
                err(f,"marketplace needs a nonempty plugins list"); continue
            for entry in entries:
                if not isinstance(entry,dict) or not entry.get("name") or "source" not in entry:
                    err(f,"marketplace entry needs name and source"); continue
                source=entry["source"]
                if isinstance(source,str): check_path(f,source,kind="dir")
                elif isinstance(source,dict):
                    if source.get("source")=="local":
                        check_path(f,source.get("path",""),kind="dir")
                    elif not any(k in source for k in ("url","repo","path")):
                        err(f,"marketplace source has no location")
                else: err(f,"invalid marketplace source")
        if f==".claude-plugin/marketplace.json":
            owner=d.get("owner")
            if not isinstance(owner,dict) or not owner.get("name"):
                err(f,"marketplace owner.name is required")

    name=cfg.get("name")
    if not allow_template and isinstance(name,str) and "[BLANK:" not in name:
        if not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*",name):
            err("agent-ready.json","name must be lowercase kebab-case")

    readme=read("README.md") if (root/"README.md").is_file() else ""
    lines=strip_code(readme)
    nonempty=[(n,l) for n,l in lines if l.strip()]
    if not nonempty or not nonempty[0][1].startswith("# "):
        err("README.md","must start with a title")
    elif len(nonempty)<2 or nonempty[1][1].startswith("#"):
        err("README.md","title must be followed by a one-line pitch")
    h2=[(n,l[3:].strip()) for n,l in lines if l.startswith("## ")]
    headings=[h for _,h in h2]
    positions=[]
    for s in SECTIONS:
        if s not in headings: err("README.md",f"missing section: {s}")
        else: positions.append(headings.index(s))
    if positions!=sorted(positions):
        err("README.md","required sections are out of order")

    def section(title):
        for i,(n,h) in enumerate(h2):
            if h==title:
                end=h2[i+1][0] if i+1<len(h2) else len(readme.splitlines())+1
                return "\n".join(l for k,l in lines if n<k<end)
        return ""
    toc=section("Table of Contents")
    for s in SECTIONS[1:]:
        if f"](#{slug(s)})" not in toc:
            err("README.md",f"table of contents missing link to {s}")
    for title in ("Getting Started","Compatibility"):
        body=section(title)
        for h in HARNESSES:
            if h.lower() not in body.lower():
                err("README.md",f"{title} missing harness: {h}")
    if not re.search(r"\]\((?:\./)?ORCHESTRATION\.md(?:#[^)]*)?\)",section("Six-Skill Orchestration")):
        err("README.md","Six-Skill Orchestration must link to ORCHESTRATION.md")

    agents=read("AGENTS.md") if (root/"AGENTS.md").is_file() else ""
    for key in ("Done","Result","Blocked","Needed"):
        if not re.search(rf"^{key}:",agents,re.M):
            err("AGENTS.md",f"missing completion report line: {key}:")
    report=[m.group(1) for m in re.finditer(r"^(Done|Result|Blocked|Needed):",agents,re.M)]
    if report[:4]!=["Done","Result","Blocked","Needed"]:
        err("AGENTS.md","completion report must be ordered Done, Result, Blocked, Needed")
    if "ORCHESTRATION.md" not in agents:
        err("AGENTS.md","must reference ORCHESTRATION.md")

    for f in POINTERS:
        if not (root/f).is_file(): continue
        text=read(f)
        base=(root/f).parent
        candidates=[m.group(1) for m in re.finditer(r"\[[^\]]*\]\(([^)\s]+)\)",text)]
        candidates += re.findall(r"(?m)^\s*@(\S+)\s*$",text)
        resolves=any(Path(os.path.normpath(str(base/c)))==root/"AGENTS.md" for c in candidates if not re.match(r"^[a-z]+://",c))
        if not resolves:
            err(f,"must point to root AGENTS.md")
        if f in ("CLAUDE.md","GEMINI.md") and not re.search(r"(?m)^\s*@(?:\./)?AGENTS\.md\s*$",text):
            err(f,"must import AGENTS.md with @AGENTS.md or @./AGENTS.md")

    skills=[]
    try:
        _,skills=convert.load(root)
    except (ValueError,OSError,TypeError) as e:
        err("agent-ready.json",str(e))
    for s in skills:
        f=s["path"]
        if f not in agents:
            err("AGENTS.md",f"skill index missing {f}")
        desc=s["description"]
        if not isinstance(desc,str) or not desc.strip():
            err(f,"skill needs a description")
        elif len(desc)>1024:
            err(f,"skill description exceeds 1024 characters")
        sn=s["original"]
        if not allow_template or "[BLANK:" not in sn:
            if not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*",sn) or len(sn)>64:
                # Existing skills are preserved; their discovery aliases are normalized.
                warnings.append(f"{f}: existing skill name does not match the Agent Skills naming format")
            elif Path(f).parent.name!=sn:
                warnings.append(f"{f}: existing skill folder differs from skill name")

    hermes=root/"adapters/hermes/plugin/plugin.yaml"
    if hermes.is_file():
        try:
            meta=convert.frontmatter("---\n"+read("adapters/hermes/plugin/plugin.yaml").rstrip()+"\n---\n")
            if meta.get("name")!=cfg.get("name"):
                err("adapters/hermes/plugin/plugin.yaml","name differs from agent-ready.json")
        except ValueError as e:
            err("adapters/hermes/plugin/plugin.yaml",str(e))

    state=data.get(convert.STATE,{}).get("files",{})
    if not isinstance(state,dict):
        err(convert.STATE,"files must be an object"); state={}
    markdown=set(["README.md","AGENTS.md",*POINTERS,"adapters/README.md"])
    markdown.update(s["path"] for s in skills)
    for f,rec in state.items():
        try: p=convert.safe(root,f)
        except ValueError as e:
            err(convert.STATE,str(e)); continue
        if not p.is_file():
            err(f,"generated file missing");continue
        if p.suffix in (".md",".mdc",".markdown") or p.name==".rules":
            markdown.add(f)

    for f in sorted(markdown):
        if not (root/f).is_file() or f=="ORCHESTRATION.md": continue
        text=read(f)
        # Snapshot adapters preserve links relative to the original native location.
        bases=[(root/f).parent]
        parts=PurePosixPath(f).parts
        snapshot=f in ("adapters/codex/AGENTS.md","adapters/openclaw/AGENTS.md","adapters/zed/AGENTS.md")
        if snapshot:
            bases=[root]
        elif len(parts)>2 and parts[0]=="adapters":
            bases.append(root.joinpath(*parts[2:]).parent)

        for n,line in strip_code(text):
            clean=re.sub(r"("+chr(96)+r"+).*?\1","",line)
            clean=ANY_BLANK.sub("",clean)
            links=[]
            for m in re.finditer(r"!?\[[^\]]*\]\(\s*(<[^>]+>|[^\s)]+)(?:\s+[\"'][^)]*[\"'])?\s*\)",clean):
                links.append(m.group(1).strip("<>"))
            ref=re.match(r"^\s*\[[^\]]+\]:\s*(\S+)",clean)
            if ref: links.append(ref.group(1).strip("<>"))
            imp=re.match(r"^\s*@(\.{0,2}/?[^\s@]+)\s*$",clean)
            if imp and ("/" in imp.group(1) or imp.group(1).endswith(".md")):
                links.append(imp.group(1))
            for link in links:
                before=len(errors)
                check_path(f,link,bases[0])
                if len(errors)>before and len(bases)>1:
                    first=errors[before:]
                    del errors[before:]
                    check_path(f,link,bases[1])
                    if len(errors)>before:
                        del errors[before:]
                        errors.extend(first)
                if len(errors)>before:
                    errors[-1]=errors[-1].replace(f"{f}:",f"{f}:{n}:",1)

    if (root/"ORCHESTRATION.md").is_file():
        actual=hashlib.sha256((root/"ORCHESTRATION.md").read_bytes()).hexdigest()
        if actual!=ORCHESTRATION_SHA256:
            err("ORCHESTRATION.md","must be an exact copy of the six-skill orchestration document")

    proof=cfg.get("verified_claims",[])
    verified=set()
    if not isinstance(proof,list):
        err("agent-ready.json","verified_claims must be a list")
    else:
        for item in proof:
            if isinstance(item,dict) and all(isinstance(item.get(k),str) and item[k].strip() for k in ("file","line","source")):
                verified.add((item["file"],item["line"]))
            else:
                err("agent-ready.json","each verified claim needs file, exact line, and source")

    scan=set(markdown)|set(MANIFESTS)|{"adapters/hermes/plugin/plugin.yaml"}
    for f in sorted(scan):
        if not (root/f).is_file(): continue
        for n,line in enumerate(read(f).splitlines(),1):
            scrub=ANY_BLANK.sub("",line)
            recorded_proof = f == "agent-ready.json" and any(
                isinstance(item, dict) and (item.get("file"), item.get("line")) in verified
                and line.strip().startswith('"line":')
                and json.loads(line.strip()[len('"line":'):].strip().rstrip(",")) == item.get("line")
                for item in (proof if isinstance(proof, list) else [])
            )
            if (f,line) not in verified and not recorded_proof:
                for label,pat in REVIEW_PATTERNS:
                    if pat.search(scrub):
                        err(f"{f}:{n}",f"possible unverified {label}; remove it or record its real source in verified_claims")
                        break
            if re.search(r"https?://(?:www\.)?kingdomlife\.site(?:[/\s)\"']|$)",line,re.I):
                err(f"{f}:{n}","links to the bare kingdomlife.site domain")
            blanks=ANY_BLANK.findall(line)
            for b in blanks:
                if ALLOWED_BLANK.fullmatch(b) and not strict:
                    warnings.append(f"{f}:{n}: {b}")
                elif allow_template and not strict:
                    continue
                else:
                    err(f"{f}:{n}",f"unresolved placeholder: {b}")

    if not any(e.startswith("agent-ready.json:") for e in errors):
        try:
            writes,_,problems=convert.plan(root)
            for p in problems: err("conversion",p)
            drift=[p for p,c in writes.items() if not (root/p).is_file() or (root/p).read_bytes()!=c.encode()]
            if drift:
                err("conversion","generated files are out of date; run scripts/agent-ready/convert.sh: "+", ".join(drift[:8]))
        except (ValueError,OSError,TypeError,KeyError) as e:
            err("conversion",str(e))

    return list(dict.fromkeys(errors)),list(dict.fromkeys(warnings))

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("repo",nargs="?",default=".")
    ap.add_argument("--allow-template",action="store_true",help="allow unfilled template placeholders")
    ap.add_argument("--strict",action="store_true",help="fail on every remaining blank")
    ap.add_argument("--json",action="store_true")
    a=ap.parse_args()
    errors,warnings=validate(a.repo,a.allow_template,a.strict)
    if a.json:
        print(json.dumps({"ok":not errors,"errors":errors,"warnings":warnings},indent=2,ensure_ascii=False))
    else:
        for e in errors: print("ERROR:",e)
        for w in warnings: print("WARNING:",w)
        print(f"{'FAIL' if errors else 'PASS'}: {len(errors)} errors, {len(warnings)} warnings")
    return 1 if errors else 0

if __name__=="__main__":
    sys.exit(main())
