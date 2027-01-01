"""Optional Hermes plugin. Installed by scripts/agent-ready/install.sh."""
import json
from pathlib import Path

SKILLS = json.loads('{"voice-id-dna": {"path": "skills/voice-id-dna/SKILL.md", "description": "Build or apply a writer\'s Voice ID DNA profile, draft in a specific writing context, check copy against a factual brief, or review preferences learned from authorized edits. Use for written language only."}}')

def register(ctx):
    here = Path(__file__).resolve().parent
    installed = here / "skills"
    candidates = [installed] if installed.is_dir() else []
    for name, info in SKILLS.items():
        path = installed / name / "SKILL.md" if candidates else here.parents[2] / info["path"]
        if not path.is_file():
            raise FileNotFoundError(f"Hermes skill missing: {path}")
        ctx.register_skill(name, path, description=info["description"])
