#!/usr/bin/env python3
"""Generate every harness adapter from agent-ready.json, AGENTS.md and the listed skills."""
import argparse, hashlib, json, os, re, sys
from pathlib import Path, PurePosixPath

BEGIN = "<!-- agent-ready:start -->"
END = "<!-- agent-ready:end -->"
STATE = ".agent-ready-generated.json"
TOOLS = ["claude-code", "codex", "codex-app", "cursor", "gemini-cli", "antigravity",
         "hermes", "openclaw", "opencode", "any", "copilot", "windsurf", "cline",
         "continue", "roo", "aider", "zed"]
ALIASES = {"gemini": "gemini-cli", "claude": "claude-code", "github-copilot": "copilot",
           "generic": "any", "codex-cli": "codex"}

def digest(s):
    return hashlib.sha256(s if isinstance(s, bytes) else s.encode()).hexdigest()

def dump(d):
    return json.dumps(d, indent=2, ensure_ascii=False) + "\n"

def safe(root, rel):
    p = PurePosixPath(rel)
    if not rel or p.is_absolute() or ".." in p.parts or "\\" in p.as_posix():
        raise ValueError(f"unsafe relative path: {rel}")
    target = Path(root) / rel
    base = Path(root).resolve()
    resolved = target.resolve()
    if resolved != base and base not in resolved.parents:
        raise ValueError(f"path escapes root: {rel}")
    cur = Path(root)
    for part in p.parts:
        cur = cur / part
        if cur.is_symlink():
            raise ValueError(f"symlink is not supported at generated path: {rel}")
    return target

def frontmatter(text):
    m = re.match(r"\A---\r?\n(.*?)\r?\n---(?:\r?\n|$)", text, re.S)
    if not m:
        raise ValueError("missing YAML frontmatter")
    raw = m.group(1)
    try:
        import yaml
    except ImportError:
        yaml = None
    if yaml:
        try:
            data = yaml.safe_load(raw)
        except yaml.YAMLError as e:
            raise ValueError(f"invalid YAML: {e}") from e
    else:
        data = {}
        lines = raw.splitlines()
        for i, line in enumerate(lines):
            mm = re.match(r"^([A-Za-z_-]+):\s*(.*)$", line)
            if not mm:
                continue
            k, v = mm.groups()
            if v in (">", ">-", "|", "|-"):
                block = []
                for nxt in lines[i+1:]:
                    if nxt and not nxt[0].isspace():
                        break
                    block.append(nxt.strip())
                data[k] = " ".join(x for x in block if x)
            elif v.startswith('"'):
                try: data[k] = json.loads(v)
                except ValueError: data[k] = v.strip('"')
            elif v.startswith("'") and v.endswith("'"):
                data[k] = v[1:-1].replace("''", "'")
            else:
                data[k] = v
    if not isinstance(data, dict):
        raise ValueError("frontmatter must be a mapping")
    return data

def load(root):
    root = Path(root)
    cfg = json.loads((root / "agent-ready.json").read_text(encoding="utf-8"))
    for k in ("name", "title", "description"):
        if not isinstance(cfg.get(k), str) or not cfg[k].strip():
            raise ValueError(f"agent-ready.json needs a nonempty {k}")
    paths = set(cfg.get("skills", []))
    if cfg.get("discover_skills", True):
        state_file = root / STATE
        tracked = json.loads(state_file.read_text()).get("files", {}) if state_file.exists() else {}
        discovered = {p.relative_to(root).as_posix() for p in (root / "skills").glob("*/SKILL.md")}
        paths.update(p for p in discovered if tracked.get(p, {}).get("kind") != "text")
    skills = []
    names = set()
    for rel in sorted(paths):
        p = PurePosixPath(rel)
        if p.is_absolute() or ".." in p.parts:
            raise ValueError(f"unsafe skill path: {rel}")
        f = root / rel
        if not f.is_file():
            raise ValueError(f"missing skill: {rel}")
        resolved = f.resolve()
        if root.resolve() not in resolved.parents:
            raise ValueError(f"skill escapes repo: {rel}")
        meta = frontmatter(f.read_text(encoding="utf-8"))
        name = meta.get("name")
        if not isinstance(name, str) or not name:
            raise ValueError(f"skill needs a name: {rel}")
        # Preserve existing nonstandard skill folders by using a stable safe alias.
        alias = name
        if "[BLANK:" not in name:
            alias = re.sub(r"[^a-z0-9-]+", "-", name.lower()).strip("-")
        if not alias or "/" in alias or alias in (".", ".."):
            raise ValueError(f"invalid skill name in {rel}")
        if alias in names:
            raise ValueError(f"duplicate skill name: {alias}")
        names.add(alias)
        skills.append({"name": alias, "original": name, "description": meta.get("description"),
                       "path": rel, "meta": meta})
    if not skills:
        raise ValueError("no skills found; add skills/<name>/SKILL.md or list existing skills")
    return cfg, skills

def normalize(tools):
    if not tools or "all" in tools:
        return list(TOOLS)
    out = []
    for group in tools:
        for t in group.split(","):
            t = ALIASES.get(t, t)
            if t == "all":
                return list(TOOLS)
            if t not in TOOLS:
                raise ValueError(f"unknown tool: {t}. Choose from: all, " + ", ".join(TOOLS))
            if t not in out:
                out.append(t)
    return out

def relpath(target, source):
    return os.path.relpath(source, str(PurePosixPath(target).parent)).replace(os.sep, "/")

def generate(root, tools=None):
    """Return {active_path: (content, kind, adapter)}."""
    root = Path(root)
    cfg, skills = load(root)
    tools = normalize(tools)
    out = {}
    base = {"name": cfg["name"], "description": cfg["description"]}
    for k in ("version", "repository", "license"):
        if cfg.get(k):
            base[k] = cfg[k]

    def add(path, content, adapter, kind="text"):
        if not isinstance(content, str):
            content = dump(content)
            kind = "json"
        out[path] = (content, kind, adapter)

    def pointer(path, adapter, body_extra="", prefix="", import_syntax=False):
        link = relpath(path, "AGENTS.md")
        body = (f"@./{link}\n" if import_syntax and not link.startswith("..") else f"@{link}\n") if import_syntax else ""
        body += f"Read [{link}]({link}) first. It is the single source of instructions for this repository.\n"
        if body_extra:
            body += body_extra
        add(path, prefix + f"{BEGIN}\n{body}{END}\n", adapter, "markdown")

    def mirror(path, skill, adapter):
        target = relpath(path, skill["path"])
        desc = skill["description"]
        content = ("---\n"
                   f"name: {json.dumps(skill['name'], ensure_ascii=False)}\n"
                   f"description: {json.dumps(desc, ensure_ascii=False)}\n"
                   "---\n\n"
                   f"Read and follow the canonical skill [{target}]({target}).\n"
                   "Resolve that skill's supporting files relative to its own folder. "
                   "This file is generated by scripts/agent-ready/convert.sh; edit the canonical skill instead.\n")
        # If the canonical skill already lives here, keep it untouched.
        if path == skill["path"]:
            return
        add(path, content, adapter)

    for t in tools:
        if t in ("any", "codex", "codex-app", "cursor", "gemini-cli", "antigravity", "hermes", "opencode"):
            for s in skills:
                mirror(f".agents/skills/{s['name']}/SKILL.md", s, "agents")
        if t == "any":
            add("plugin.json", {"$schema": "https://agent-plugins.org/schemas/1.0.0/plugin.schema.json", **base}, "agents")
        if t == "claude-code":
            pointer("CLAUDE.md", "claude-code", import_syntax=True)
            add(".claude-plugin/plugin.json", {**base, "skills": "./skills/"}, "claude-code")
            market = f"{cfg['name']}-marketplace"
            add(".claude-plugin/marketplace.json", {
                "name": market,
                "owner": {"name": cfg.get("owner") or "ClawKingAI"},
                "plugins": [{"name": cfg["name"], "source": "./", "description": cfg["description"]}]
            }, "claude-code")
            for s in skills:
                mirror(f".claude/skills/{s['name']}/SKILL.md", s, "claude-code")
        if t in ("codex", "codex-app"):
            add(".codex-plugin/plugin.json", {**base, "skills": "./skills/"}, "codex")
            add(".agents/plugins/marketplace.json", {
                "name": f"{cfg['name']}-marketplace",
                "interface": {"displayName": cfg["title"]},
                "plugins": [{"name": cfg["name"],
                    "source": {"source": "local", "path": "./"},
                    "policy": {"installation": "AVAILABLE", "authentication": "ON_INSTALL"},
                    "category": "Developer Tools"}]
            }, "codex")
            out["adapters/codex/AGENTS.md"] = ((root / "AGENTS.md").read_text(encoding="utf-8"), "adapter", "codex")
        if t == "cursor":
            pointer(".cursor/rules/agent-ready.mdc", "cursor",
                    prefix='---\ndescription: "Follow the universal instructions in AGENTS.md"\nalwaysApply: true\n---\n')
            add(".cursor-plugin/plugin.json", {**base, "skills": "./skills/"}, "cursor")
        if t == "gemini-cli":
            pointer("GEMINI.md", "gemini", import_syntax=True)
            add("gemini-extension.json", {**{k:v for k,v in base.items() if k in ("name","version","description")},
                                         "contextFileName": "GEMINI.md"}, "gemini-extensions")
        if t == "antigravity":
            add(".antigravity-plugin/plugin.json", {
                "$schema": "https://antigravity.google/schemas/v1/plugin.json", **base}, "antigravity")
        if t == "hermes":
            manifest = "".join(f"{k}: {json.dumps(base[k], ensure_ascii=False)}\n"
                               for k in ("name","version","description") if k in base)
            out["adapters/hermes/plugin/plugin.yaml"] = (manifest, "adapter", "hermes")
            skill_map = {s["name"]: {"path": s["path"], "description": s["description"]} for s in skills}
            plugin = '''"""Optional Hermes plugin. Installed by scripts/agent-ready/install.sh."""
import json
from pathlib import Path

SKILLS = json.loads(%r)

def register(ctx):
    here = Path(__file__).resolve().parent
    installed = here / "skills"
    candidates = [installed] if installed.is_dir() else []
    for name, info in SKILLS.items():
        path = installed / name / "SKILL.md" if candidates else here.parents[2] / info["path"]
        if not path.is_file():
            raise FileNotFoundError(f"Hermes skill missing: {path}")
        ctx.register_skill(name, path, description=info["description"])
''' % json.dumps(skill_map, ensure_ascii=False)
            out["adapters/hermes/plugin/__init__.py"] = (plugin, "adapter", "hermes")
        if t == "openclaw":
            out["adapters/openclaw/AGENTS.md"] = ((root / "AGENTS.md").read_text(encoding="utf-8"), "adapter", "openclaw")
            out["adapters/openclaw/IDENTITY.md"] = (
                f"# {cfg['title']}\n\n{cfg['description']}\n\nFollow [AGENTS.md](AGENTS.md).\n", "adapter", "openclaw")
        if t == "opencode":
            add("opencode.json", {"$schema": "https://opencode.ai/config.json",
                                  "skills": ["./.agents/skills"]}, "opencode")
        if t == "copilot":
            pointer(".github/copilot-instructions.md", "github-copilot")
        if t == "windsurf":
            pointer(".windsurf/rules/agent-ready.md", "windsurf", prefix="---\ntrigger: always_on\n---\n")
        if t == "cline":
            pointer(".clinerules/agent-ready.md", "cline")
        if t == "continue":
            pointer(".continue/rules/agent-ready.md", "continue",
                    prefix='---\nname: "Repository instructions"\nalwaysApply: true\n---\n')
        if t == "roo":
            pointer(".roo/rules/agent-ready.md", "roo")
        if t == "aider":
            pointer("CONVENTIONS.md", "aider")
        if t == "zed":
            out["adapters/zed/AGENTS.md"] = ((root / "AGENTS.md").read_text(encoding="utf-8"), "adapter", "zed")

    # Keep canonical plugin skills discoverable even when existing skills live elsewhere.
    # Root skills/ wrappers point to the original location without moving it.
    for s in skills:
        root_skill = f"skills/{s['name']}/SKILL.md"
        if s["path"] != root_skill and s["path"].split("/")[0] != "skills":
            mirror(root_skill, s, "agents")

    # Executor Protocol layout: adapters/<harness>/<native file>.
    for path, (content, kind, adapter) in list(out.items()):
        if path.startswith("adapters/"):
            continue
        if kind == "text" and path.endswith("/SKILL.md"):
            continue
        out[f"adapters/{adapter}/{path}"] = (content, "adapter", adapter)
    return out

def block_of(text):
    if BEGIN not in text and END not in text:
        return None
    if text.count(BEGIN) != 1 or text.count(END) != 1:
        raise ValueError("malformed agent-ready markers")
    a, b = text.index(BEGIN), text.index(END)
    if b < a:
        raise ValueError("malformed agent-ready markers")
    b += len(END)
    if text[b:b+1] == "\n":
        b += 1
    return text[a:b]

def merge_json(existing, generated, path, label):
    if not isinstance(existing, dict) or not isinstance(generated, dict):
        raise ValueError(f"{label}: expected JSON objects")
    result = dict(existing)
    for k, v in generated.items():
        sub = f"{label}.{k}"
        if k not in result:
            result[k] = v
        elif result[k] == v:
            continue
        elif isinstance(result[k], dict) and isinstance(v, dict):
            result[k] = merge_json(result[k], v, path, sub)
        elif k == "skills" and path == "opencode.json":
            a = result[k] if isinstance(result[k], list) else [result[k]]
            result[k] = a + [x for x in v if x not in a]
        elif k == "plugins" and isinstance(result[k], list) and isinstance(v, list):
            merged = list(result[k])
            for item in v:
                matches = [x for x in merged if isinstance(x, dict) and x.get("name") == item.get("name")]
                if not matches:
                    merged.append(item)
                elif matches[0].get("source") != item.get("source"):
                    raise ValueError(f"{sub}: conflicting existing plugin {item.get('name')}; merge manually")
            result[k] = merged
        elif k == "name" and path in (".claude-plugin/marketplace.json", ".agents/plugins/marketplace.json"):
            # Keep the repository's existing marketplace identity.
            continue
        elif k == "$schema":
            if path != "opencode.json":
                raise ValueError(f"{sub}: conflicting schema; merge manually")
        elif k == "interface" or k == "owner":
            raise ValueError(f"{sub}: conflict; merge manually")
        else:
            raise ValueError(f"{sub}: existing value conflicts with generated value; reconcile in agent-ready.json or merge manually")
    return result

def plan(root, tools=None, adopt=False):
    root = Path(root)
    state_path = safe(root, STATE)
    state = json.loads(state_path.read_text()) if state_path.exists() else {"files": {}}
    generated = generate(root, tools)
    writes, errors = {}, []
    newstate = {"files": dict(state.get("files", {}))}

    def previous_ok(path, current):
        rec = state.get("files", {}).get(path)
        return bool(rec and current is not None and rec["sha256"] == digest(current))

    for path, (content, kind, adapter) in generated.items():
        try:
            f = safe(root, path)
            current = f.read_text(encoding="utf-8") if f.exists() else None
            desired = content
            tracked = current
            if kind == "markdown":
                newblock = block_of(content)
                tracked = block_of(current) if current is not None else None
                if current is not None:
                    if tracked is not None:
                        if not previous_ok(path, tracked) and tracked != newblock:
                            raise ValueError("generated block was edited; preserve those edits and regenerate")
                        desired = current.replace(tracked, newblock, 1)
                    elif path.startswith("CLAUDE") or path in ("GEMINI.md",) or not content.startswith("---"):
                        desired = current + ("" if not current or current.endswith("\n") else "\n") + ("\n" if current else "") + newblock
                    else:
                        # Preserve existing frontmatter and append only the managed body.
                        if not current.startswith("---"):
                            cut = content.index(BEGIN)
                            desired = content[:cut] + current + ("" if current.endswith("\n") else "\n") + "\n" + newblock
                        else:
                            desired = current + ("" if current.endswith("\n") else "\n") + "\n" + newblock
                tracked_desired = newblock
            else:
                tracked_desired = content
                was_merged = bool(state.get("files", {}).get(path, {}).get("merged"))
                if kind == "json" and was_merged and previous_ok(path, current):
                    desired = dump(merge_json(json.loads(current), json.loads(content), path, path))
                    tracked_desired = desired
                elif current is not None and current != content and not previous_ok(path, current):
                    if kind == "json" and (adopt or (path in state.get("files", {}) and state["files"][path].get("merged") and previous_ok(path, current))):
                        desired = dump(merge_json(json.loads(current), json.loads(content), path, path))
                    elif kind == "json" and path in state.get("files", {}) and state["files"][path].get("merged"):
                        prev = state["files"][path]
                        if prev["sha256"] == digest(current):
                            desired = dump(merge_json(json.loads(current), json.loads(content), path, path))
                        else:
                            raise ValueError("merged JSON was edited; review it before regenerating")
                    else:
                        raise ValueError("existing file differs; use --adopt for initial additive JSON merge, or reconcile manually")
                    tracked_desired = desired

            merged = bool(state.get("files", {}).get(path, {}).get("merged"))
            if kind == "json" and current is not None and path not in state.get("files", {}) and current != content:
                merged = True
            writes[path] = desired
            rec = {"sha256": digest(tracked_desired), "kind": kind}
            if merged:
                rec["merged"] = True
            newstate["files"][path] = rec
        except (ValueError, OSError, UnicodeError) as e:
            errors.append(f"{path}: {e}")

    # Adapter copies mirror the final active files, including preserved existing content.
    for path in list(writes):
        _, kind, adapter = generated[path]
        ap = f"adapters/{adapter}/{path}"
        if not path.startswith("adapters/") and ap in writes:
            source = writes[path]
            if kind == "markdown":
                fm = re.match(r"\A---\r?\n.*?\r?\n---(?:\r?\n|$)", source, re.S)
                source = (fm.group(0) if fm else "") + block_of(source)
            writes[ap] = source
            newstate["files"][ap] = {"sha256": digest(source), "kind": "adapter"}
    return writes, newstate, errors

def write_text(path, content):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(content.encode("utf-8"))

def convert(root, tools=None, adopt=False, check=False, dry_run=False, quiet=False):
    root = Path(root).resolve()
    writes, state, errors = plan(root, tools, adopt)
    if errors:
        raise ValueError("conversion stopped before writing:\n" + "\n".join(errors))
    writes[STATE] = dump(state)
    changed = [p for p, c in writes.items()
               if not (root / p).is_file() or (root / p).read_bytes() != c.encode("utf-8")]
    stale = sorted(set(state["files"]) - set(writes)) if not tools or "all" in tools else []
    if check:
        if changed:
            raise ValueError("generated files are missing or out of date:\n" + "\n".join(changed))
    elif not dry_run:
        for p in changed:
            write_text(root / p, writes[p])
    if not quiet:
        print(f"{'Would change' if dry_run else 'Checked' if check else 'Changed'} {len(changed)} files; {len(writes)-1} generated outputs.")
        for p in stale:
            print(f"Notice: previously generated file no longer produced: {p}. Review it manually; it was not deleted.")
    return changed

def default_root():
    return Path(__file__).resolve().parents[2]

def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--root", type=Path, default=default_root())
    ap.add_argument("--tool", action="append", help="tool name, comma-separated names, or all")
    ap.add_argument("--check", action="store_true", help="fail if generated files differ; write nothing")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--adopt", action="store_true", help="additively merge existing JSON manifests on first conversion")
    ap.add_argument("--list", action="store_true")
    a = ap.parse_args()
    try:
        if a.list:
            print("\n".join(TOOLS)); return 0
        convert(a.root, a.tool, a.adopt, a.check, a.dry_run)
        return 0
    except (ValueError, OSError) as e:
        print(f"Error: {e}", file=sys.stderr)
        return 1

if __name__ == "__main__":
    sys.exit(main())
