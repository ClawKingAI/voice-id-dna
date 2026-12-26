"""Explicit handoffs of checked drafts within a single audience."""
from datetime import datetime, timezone
import json
from pathlib import Path
import re
from uuid import uuid4

from . import feedback, studio_learning, weekly

MAX_DRAFTS = 20
MAX_BYTES = 2 * 1024 * 1024
_FULL = "Saved drafts are full. Ask the owner to remove an older draft first."
_STALE = "The preview or preferences changed. Check this draft again before saving."
_FIELDS = {"id", "original", "checked", "edited", "saved", "revision", "byOwner"}


def _plain(text):
    return (isinstance(text, str) and not feedback._CONTROL.search(text)
            and len(text.encode("utf-8")) <= 256 * 1024)


def _valid(row):
    return (isinstance(row, dict) and set(row) == _FIELDS
            and isinstance(row["id"], str) and re.fullmatch("[a-f0-9]{32}", row["id"])
            and type(row["byOwner"]) is bool and type(row["revision"]) is int
            and row["revision"] >= 0 and _plain(row["original"]) and row["original"].strip()
            and _plain(row["checked"]) and (row["edited"] is None or _plain(row["edited"]))
            and isinstance(row["saved"], str) and datetime.fromisoformat(row["saved"]).tzinfo is not None)


def read(desk: Path) -> list[dict]:
    """Atomic replacement keeps readers on the previous or next complete snapshot."""
    path = desk / "drafts.json"
    if desk.is_symlink():
        raise ValueError("Choose an audience folder without links.")
    weekly._regular(path)
    if not path.exists():
        return []
    try:
        with path.open("rb") as handle:
            raw = handle.read(MAX_BYTES + 1)
        if len(raw) <= MAX_BYTES:
            rows = json.loads(raw)
            if (isinstance(rows, list) and len(rows) <= MAX_DRAFTS and all(map(_valid, rows))
                    and len({row["id"] for row in rows}) == len(rows)):
                return rows
    except (ValueError, RecursionError):
        pass
    raise ValueError("Cannot read the saved drafts. Check the local copy before making changes.")


def _write(desk, rows):
    encoded = weekly._encoded(rows)
    if len(rows) > MAX_DRAFTS or len(encoded) > MAX_BYTES:
        raise ValueError(_FULL)
    with weekly._stage(desk / "drafts.json", encoded):
        pass


def save(desk: Path, body: dict, actor: str) -> dict:
    """Store the exact checked text and keep any human edits separate."""
    original, revision = body.get("text"), body.get("revision")
    checked = studio_learning.preview(desk, original)["text"]
    if checked != body.get("checked") or type(revision) is not int:
        raise ValueError(_STALE)
    edited = body.get("edited")
    if not _plain(checked) or (edited is not None and not _plain(edited)):
        raise ValueError("Use plain text up to 256 KiB per version.")
    content = dict(original=original, checked=checked, edited=None if edited == checked else edited,
                   byOwner=actor == "owner", revision=revision)
    with weekly.locked(desk):
        if revision != len(weekly._load(desk, desk.name)["history"]):
            raise ValueError(_STALE)
        rows = read(desk)
        if any(all(row[key] == value for key, value in content.items()) for row in rows):
            raise ValueError("This version is already saved for review.")
        draft = dict(content, id=uuid4().hex, saved=datetime.now(timezone.utc).isoformat(timespec="seconds"))
        _write(desk, [draft, *rows])
        return {"draft": draft}


def remove(desk: Path, draft_id: str) -> None:
    with weekly.locked(desk):
        rows = read(desk)
        remaining = [row for row in rows if row["id"] != draft_id]
        if len(remaining) == len(rows):
            raise ValueError("This draft is unavailable. Reload the saved drafts.")
        _write(desk, remaining)
