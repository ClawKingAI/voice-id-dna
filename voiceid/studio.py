"""Local workspace service. Only the host selects the writer's private folder."""

from contextlib import contextmanager
from pathlib import Path
from shutil import rmtree
from tempfile import TemporaryDirectory

from . import ingest, studio_drafts as drafts, studio_learning as learning, studio_profile as profiles, weekly

CONTEXTS = {"customer": "Customer message", "social": "Social post",
            "essay": "Essay", "executive": "Executive memo"}
_EXAMPLES = Path(__file__).resolve().parent.parent / "examples"


def desk_path(home: Path, register: str) -> Path:
    """Path for the existing weekly command and the local weekly scanner."""
    if not isinstance(register, str) or register not in CONTEXTS:
        raise ValueError("Choose a writing audience.")
    if not isinstance(home, Path) or home.is_symlink():
        raise ValueError("Choose a private workspace folder.")
    root = home / "studio"
    if root.is_symlink() or (root / register).is_symlink():
        raise ValueError("Choose a workspace without linked folders.")
    return root / register


def _seed(root: Path):
    rows, _ = ingest.load(_EXAMPLES / "studio.jsonl")
    edits = list(ingest._records((_EXAMPLES / "edits.jsonl").read_bytes(), ".jsonl"))
    for register in CONTEXTS:
        desk = root / register
        profiles.save(desk, [row for row in rows if row["register"] == register])
        records = [weekly._encoded(row) for _, row in edits if row["register"] == register]
        if records:
            with weekly._stage(desk / "edits.jsonl", b"\n".join(records) + b"\n"):
                pass
            weekly.run(desk, register)


def _initialize(root: Path, demo: bool):
    marker = root / ".workspace"
    expected = b"voiceid/demo/1" if demo else b"voiceid/private/1"
    if root.exists():
        weekly._regular(marker)
        if not marker.is_file() or marker.read_bytes() != expected:
            raise ValueError("Choose a separate workspace for demo and private writing.")
        return
    with TemporaryDirectory(dir=root.parent) as name:
        staged = Path(name) / "studio"
        staged.mkdir(mode=0o700)
        if demo:
            _seed(staged)
        with weekly._stage(staged / marker.name, expected):
            pass
        staged.rename(root)


@contextmanager
def _workspace(home: Path, register: str, demo: bool):
    desk = desk_path(home, register)
    if type(demo) is not bool:
        raise ValueError("Choose a workspace type.")
    home.mkdir(mode=0o700, parents=True, exist_ok=True)
    with weekly.locked(home / ".studio-lock"):
        _initialize(desk.parent, demo)
        yield desk


def state(home: Path, register: str, demo: bool, *, scoped: bool = False) -> dict:
    """Open the same persisted policies as the CLI without initiating a review."""
    with _workspace(home, register, demo) as desk:
        keys = [register] if scoped else list(CONTEXTS)
        rows = {key: profiles.read(desk_path(home, key)) for key in keys}
        contexts = [{"id": key, "label": CONTEXTS[key], **profiles.counts(rows[key])}
                    for key in keys]
        return dict(register=register, demo=demo, contexts=contexts,
                    profile=profiles.describe(rows[register], register), drafts=drafts.read(desk),
                    **learning.read(desk))


def action(home: Path, register: str, demo: bool, op: str, body: dict, actor: str) -> dict:
    """Apply one action inside the workspace authorized by the host."""
    if not isinstance(body, dict) or not isinstance(op, str):
        raise ValueError("Choose an action and supply its fields.")
    with _workspace(home, register, demo) as desk:
        if op == "import":
            profiles.append(desk, body.get("samples"))
        elif op == "removeSample":
            profiles.remove(desk, body.get("id"))
        elif op == "correct":
            learning.correct(desk, body.get("before"), body.get("after"))
        elif op == "refresh":
            weekly.run(desk, register)
        elif op == "review":
            learning.review(desk, body)
        elif op == "undo":
            if type(body.get("revision")) is not int:
                raise ValueError("Review the current revision before undoing.")
            weekly.rollback(desk, expected_revision=body["revision"])
            weekly.run(desk, register)
        elif op == "saveDraft":
            return drafts.save(desk, body, actor)
        elif op == "removeDraft":
            drafts.remove(desk, body.get("id"))
        elif op == "preview":
            return learning.preview(desk, body.get("text"))
        elif op == "reset" and demo:
            rmtree(desk.parent)
            _initialize(desk.parent, True)
        elif op == "erase" and not demo and body.get("confirm") == "ERASE":
            rmtree(desk.parent)
        else:
            raise ValueError("This action is unavailable or needs confirmation.")
    return {}
