#!/usr/bin/env python3
"""Install this repository's skills into detected or selected AI agent harnesses."""
import argparse, json, os, re, shutil, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from convert import TOOLS, normalize, load, default_root, safe

# Documented owner blanks stay in skill text. Unfilled template placeholders still block install.
ALLOWED_BLANK=re.compile(r"\[BLANK:\s*ask David:\s*[^\]]+\]")
ANY_BLANK=re.compile(r"\[BLANK:[^\]]*\]")

def unresolved_placeholders(text):
    return [b for b in ANY_BLANK.findall(text) if not ALLOWED_BLANK.fullmatch(b)]

DETECT = {
 "claude-code": (["claude"], [".claude"]),
 "codex": (["codex"], [".codex"]),
 "codex-app": ([], []),
 "cursor": (["cursor", "cursor-agent"], [".cursor"]),
 "gemini-cli": (["gemini"], [".gemini/settings.json", ".gemini/extensions"]),
 "antigravity": (["agy", "antigravity"], [".gemini/antigravity", ".gemini/config"]),
 "hermes": (["hermes"], [".hermes"]),
 "openclaw": (["openclaw"], [".openclaw"]),
 "opencode": (["opencode"], [".config/opencode"]),
 "any": ([], []),
 "copilot": (["copilot"], [".copilot"]),
 "windsurf": (["windsurf"], [".codeium/windsurf"]),
 "cline": (["cline"], [".cline"]),
 "continue": (["cn"], [".continue"]),
 "roo": ([], [".roo"]),
 "aider": (["aider"], [".aider.conf.yml"]),
 "zed": (["zed", "zeditor"], [".config/zed"]),
}
HOME_SKILLS = {
 "claude-code": ".claude/skills",
 "codex": ".agents/skills",
 "codex-app": ".agents/skills",
 "cursor": ".cursor/skills",
 "gemini-cli": ".gemini/skills",
 "antigravity": ".gemini/config/skills",
 "hermes": ".hermes/skills",
 "openclaw": ".openclaw/workspace/skills",
 "opencode": ".config/opencode/skills",
 "any": ".agents/skills",
}
PROJECT_RULES = {
 "claude-code": "CLAUDE.md",
 "codex": "AGENTS.md", "codex-app": "AGENTS.md", "any": "AGENTS.md",
 "cursor": ".cursor/rules/{name}.mdc",
 "gemini-cli": "GEMINI.md",
 "antigravity": "AGENTS.md", "hermes": "AGENTS.md",
 "openclaw": "AGENTS.md", "opencode": "AGENTS.md",
 "copilot": ".github/copilot-instructions.md",
 "windsurf": ".windsurf/rules/{name}.md",
 "cline": ".clinerules/{name}.md",
 "continue": ".continue/rules/{name}.md",
 "roo": ".roo/rules/{name}.md",
 "aider": "CONVENTIONS.md", "zed": "AGENTS.md",
}

def detected(home):
    return [t for t,(commands,markers) in DETECT.items()
            if any(shutil.which(c) for c in commands) or any((home/m).exists() for m in markers)]

def project_skills(tool):
    return {"claude-code":".claude/skills","cursor":".cursor/skills",
            "openclaw":"skills","opencode":".opencode/skills"}.get(tool,".agents/skills")

def files_in(folder):
    for p in sorted(Path(folder).rglob("*")):
        if "__pycache__" in p.parts or p.name == ".DS_Store":
            continue
        if p.is_symlink():
            raise ValueError(f"cannot install symlink: {p}")
        if p.is_file():
            yield p, p.relative_to(folder).as_posix()

def install(root, tools=None, home=None, project=None, dry_run=False):
    root=Path(root).resolve()
    home=Path(home or Path.home()).expanduser().resolve()
    cfg,skills=load(root)
    inputs=json.dumps(cfg)+"".join((root/s["path"]).read_text(encoding="utf-8") for s in skills)
    if unresolved_placeholders(inputs):
        raise ValueError("fill the placeholders in agent-ready.json and skill frontmatter before installing")
    tools=normalize(tools) if tools else detected(home)
    if not tools:
        tools=["any"]
        print("No supported tool detected; using the generic Agent Skills location.")
    base=Path(project).expanduser().resolve() if project else home
    if project and not base.is_dir():
        raise ValueError(f"target project does not exist: {base}")
    if project and base==root:
        print("Target is this repository. Run scripts/agent-ready/convert.sh to refresh its active harness files.")
        return []

    planned={}
    modes={}
    allowed_changes=set()

    def put(rel,data,executable=False):
        safe(base,rel)
        if rel in planned and planned[rel]!=data:
            raise ValueError(f"conflicting install outputs: {rel}")
        planned[rel]=data
        modes[rel]=modes.get(rel,False) or executable

    def add_rule(t):
        rel=PROJECT_RULES[t].format(name=cfg["name"])
        target=safe(base,rel)
        current=(planned[rel] if rel in planned else target.read_bytes() if target.exists() else None)
        begin=f"<!-- agent-ready:{cfg['name']}:start -->"
        end=f"<!-- agent-ready:{cfg['name']}:end -->"
        block=f"{begin}\nFor {cfg['title']}, read .agent-ready/{cfg['name']}/AGENTS.md.\n{end}\n"
        if current is None:
            prefix={
                "cursor":'---\ndescription: "Read the installed repository instructions"\nalwaysApply: true\n---\n',
                "windsurf":"---\ntrigger: always_on\n---\n",
                "continue":'---\nname: "Installed repository instructions"\nalwaysApply: true\n---\n'
            }.get(t,"")
            result=prefix+block
        else:
            text=current.decode("utf-8")
            if begin in text or end in text:
                if text.count(begin)!=1 or text.count(end)!=1:
                    raise ValueError(f"malformed markers in {rel}")
                a=text.index(begin); b=text.index(end)
                if b<a: raise ValueError(f"malformed markers in {rel}")
                b+=len(end)
                if text[b:b+1]=="\n": b+=1
                result=text[:a]+block+text[b:]
            else:
                result=text+("" if not text or text.endswith("\n") else "\n")+"\n"+block
            allowed_changes.add(rel)
        planned[rel]=result.encode()

    for t in tools:
        if not project and t not in HOME_SKILLS:
            raise ValueError(f"{t} uses project instructions; rerun with --project /path/to/project")
        directory=project_skills(t) if project else HOME_SKILLS[t]
        for s in skills:
            src=root/s["path"]
            target=f"{directory}/{s['name']}"
            items=[(src,"SKILL.md")] if src.parent==root else files_in(src.parent)
            for p,rel in items:
                put(f"{target}/{rel}",p.read_bytes(),bool(p.stat().st_mode & 0o111))
        if project:
            for name in ("AGENTS.md","ORCHESTRATION.md"):
                put(f".agent-ready/{cfg['name']}/{name}",(root/name).read_bytes())
            add_rule(t)

    changes=[]; errors=[]
    for rel,data in sorted(planned.items()):
        target=safe(base,rel)
        if target.exists():
            if not target.is_file():
                errors.append(f"{target}: not a file")
            elif target.read_bytes()!=data:
                if rel in allowed_changes: changes.append((rel,data))
                else: errors.append(f"{target}: existing file differs")
        else:
            parent=target.parent
            while parent!=base and base in parent.parents:
                if parent.exists() and not parent.is_dir():
                    errors.append(f"{parent}: parent is not a directory")
                    break
                parent=parent.parent
            changes.append((rel,data))
    if errors:
        raise ValueError("installation stopped before writing:\n"+"\n".join(errors))
    for rel,data in changes:
        target=base/rel
        if dry_run:
            print(f"Would install {target}")
        else:
            target.parent.mkdir(parents=True,exist_ok=True)
            target.write_bytes(data)
            if modes.get(rel):
                target.chmod(target.stat().st_mode | 0o111)
    print(f"{'Dry run: ' if dry_run else ''}{len(changes)} files {'to install' if dry_run else 'installed'} for {', '.join(tools)}.")
    if "hermes" in tools and project:
        print("Hermes: run hermes skills trust in the target project if asked to trust project skills.")
    if "aider" in tools:
        print("Aider: start with aider --read CONVENTIONS.md.")
    return changes

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--root",type=Path,default=default_root())
    ap.add_argument("--tool",action="append",help="tool name; repeatable, comma-separated, or all")
    ap.add_argument("--project",type=Path,help="install into another existing project instead of user directories")
    ap.add_argument("--dry-run",action="store_true",help="show changes without writing")
    ap.add_argument("--list",action="store_true",help="list tools and whether they are detected")
    ap.add_argument("--no-interactive",action="store_true",help="accepted for compatibility; installer never prompts")
    a=ap.parse_args()
    try:
        if a.list:
            found=detected(Path.home())
            for t in TOOLS: print(f"{t}\t{'detected' if t in found else '-'}")
            return 0
        tools=normalize(a.tool) if a.tool else None
        if a.tool and "all" in [x for group in a.tool for x in group.split(",")] and not a.project:
            tools=list(HOME_SKILLS)
        install(a.root,tools,home=Path.home(),project=a.project,dry_run=a.dry_run)
        return 0
    except (ValueError,OSError,UnicodeError) as e:
        print(f"Error: {e}",file=sys.stderr)
        return 1

if __name__=="__main__":
    sys.exit(main())
