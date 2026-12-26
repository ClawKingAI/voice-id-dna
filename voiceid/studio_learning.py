"""Studio adapter for the weekly desk and a non-destructive draft preview."""

from collections import Counter
import json
from pathlib import Path
import re

from . import feedback, weekly

_CHOICES = {"approve": True, "reject": False, "defer": None}
_STALE = "These suggestions changed. Refresh the review before deciding."
# Protect common explicit quotations, block quotes, code and web/email addresses.
_PROTECTED = re.compile(
    r'(?m)^[ \t]*>[^\n]*|\x60{3}[\s\S]*?\x60{3}|\x60[^\x60]*\x60|'
    r'"[^"]*"|“[^”]*”|‘[^‘\n]*?’(?!\w)|(?<!\w)\'[^\n]+?\'(?!\w)|'
    r'(?:https?://|www\.)\S+|(?<![\w.+-])[\w.+-]+@[\w.-]+'
)


def _deferred(desk: Path) -> dict:
    path = desk / "deferred.json"
    weekly._regular(path)
    if not path.exists():
        return {}
    try:
        values = json.loads(path.read_bytes())
        if isinstance(values, dict) and all(type(n) is int for n in values.values()):
            return values
    except (ValueError, RecursionError):
        pass
    raise ValueError("Cannot read the saved list of deferred suggestions.")


def _edits(desk: Path, latest: dict) -> list[dict]:
    raw = weekly._source(desk, latest).decode("utf-8-sig")
    try:
        records = [(n, json.loads(line)) for n, line in enumerate(raw.split("\n"), 1)
                   if line.strip()]
        return [{"line": n, "before": row["before"], "after": row["after"]}
                for n, row in records if row["register"] == desk.name]
    except (ValueError, KeyError, TypeError, RecursionError):
        raise ValueError("Cannot read the saved corrections.") from None


def _rule(rule: dict) -> dict:
    return dict(id=weekly._rule_id(rule), old=rule["phrase"], new=rule["replacement"],
                kind="replace" if rule["replacement"] else "remove")


def read(desk: Path) -> dict:
    with weekly.locked(desk):
        snapshot = weekly._load(desk, desk.name)
        latest = weekly._latest(snapshot)
        edits = _edits(desk, latest)
        pending = snapshot["pending"] or {}
        deferred = _deferred(desk)
        queue = [{**_rule(r), "support": r["support"], "evidence": r["evidence_lines"],
                  "conflicts": r["conflicts"], "deferred": deferred.get(r["id"]) == r["support"]}
                 for r in pending.get("rules", [])]
        alerts = {r["phrase"]: r["lines"] for r in pending.get("active_conflicts", [])}
        active = [{**_rule(r), "support": r["support"], "evidence": r["evidence_lines"],
                   "conflicts": alerts.get(r["phrase"], []), "deferred": False}
                  for r in latest["policy"]["rules"]]
        return dict(queue=queue, active=active, edits=edits, dirty=bool(edits and not pending),
                    revision=len(snapshot["history"]), candidate=pending.get("candidate_id") or "",
                    canUndo=latest["parent"] is not None)


def correct(desk: Path, before: str, after: str):
    try:
        pair = tuple(feedback._keys(feedback._parts(t)) for t in (before, after))
    except ValueError:
        raise ValueError("Use plain text with 1 to 1,500 tokens on each side.") from None
    if pair[0] == pair[1]:
        raise ValueError("Change the wording to record a correction.")
    with weekly.locked(desk):
        latest = weekly._latest(weekly._load(desk, desk.name))
        if any((weekly._key(r["before"]), weekly._key(r["after"])) == pair
               for r in _edits(desk, latest)):
            raise ValueError("This correction is already saved. Choose a different example.")
    weekly.correct(desk, desk.name, before, after)


def review(desk: Path, body: dict):
    decision = body.get("decision")
    if not isinstance(decision, str) or decision not in _CHOICES:
        raise ValueError("Choose approve, reject or defer.")
    with weekly.locked(desk):
        state = weekly._load(desk, desk.name)
        pending = state["pending"]
        if (type(body.get("revision")) is not int or body["revision"] != len(state["history"])
                or not pending or not body.get("candidate")
                or body["candidate"] != pending["candidate_id"]):
            raise ValueError(_STALE)
        votes = {r["id"]: _CHOICES[decision] if r["id"] == body.get("id") else None
                 for r in pending["rules"]}
        if not isinstance(body.get("id"), str) or body["id"] not in votes:
            raise ValueError(_STALE)
        deferred = {k: v for k, v in _deferred(desk).items() if k != body["id"]}
        if decision == "defer":
            target = next(r for r in pending["rules"] if r["id"] == body["id"])
            deferred[body["id"]] = target["support"]
    weekly.review(desk, body["candidate"], votes, allow_defer=True)
    with weekly._stage(desk / "deferred.json", weekly._encoded(deferred)):
        pass
    if decision != "defer":
        weekly.run(desk, desk.name)


def _hits(text: str, active: dict):
    """Choose the longest match at a position, never rescan a replacement."""
    tokens = list(feedback._TOKEN.finditer(text))
    words = feedback._keys(tokens)
    sizes = sorted({len(key) for key in active}, reverse=True)
    protected = iter(_PROTECTED.finditer(text))
    region = next(protected, None)
    i = 0
    while i < len(words):
        start = tokens[i].start()
        while region and region.end() <= start:
            region = next(protected, None)
        for size in sizes:
            key = words[i:i + size]
            if len(key) == size and key in active:
                end = tokens[i + size - 1].end()
                if (region and region.start() < end) or "\n" in text[start:end]:
                    continue
                yield key, start, end
                i += size
                break
        else:
            i += 1


def _sentence_start(text: str, start: int) -> bool:
    while start and text[start - 1] in " \t":
        start -= 1
    return not start or text[start - 1] in ".!?\n"


def _substitute(text: str, active: dict) -> dict:
    hits, pieces = Counter(), []
    cursor, capitalize = 0, False
    for index, (key, start, end) in enumerate(_hits(text, active)):
        if index >= 10_000:
            raise ValueError("Over 10,000 matches. Preview a shorter draft.")
        hits[key] += 1
        prefix, replacement = text[cursor:start], active[key]["replacement"]
        if capitalize and prefix:
            prefix = prefix[0].upper() + prefix[1:]
            capitalize = False
        opening = _sentence_start(text, start)
        if replacement:
            if capitalize or text[start].isupper() and opening:
                replacement = replacement[0].upper() + replacement[1:]
            elif text[start].islower() and replacement.istitle() and replacement != "I":
                replacement = replacement[0].lower() + replacement[1:]
            capitalize = False
        else:
            capitalize = capitalize or opening
            if opening and end < len(text) and text[end] in ",;:":
                end += 1
            if end == len(text) or text[end] in ".,;:!?":
                prefix = prefix.rstrip(" \t")
            else:
                while end < len(text) and text[end] in " \t":
                    end += 1
        pieces.extend([prefix, replacement])
        cursor = end
    tail = text[cursor:]
    pieces.append(tail[0].upper() + tail[1:] if capitalize and tail else tail)
    return dict(text="".join(pieces),
                changes=[{**_rule(active[key]), "count": count} for key, count in hits.items()])


def preview(desk: Path, text: str) -> dict:
    """Return a temporary alternative. No original or generated draft is stored."""
    if (not isinstance(text, str) or not text.strip() or feedback._CONTROL.search(text)
            or len(text.encode("utf-8")) > 256 * 1024):
        raise ValueError("Enter a plain text draft of up to 256 KiB.")
    with weekly.locked(desk):
        snapshot = weekly._load(desk, desk.name)
        active = feedback._approved(weekly._latest(snapshot)["policy"], desk.name)
        revision = len(snapshot["history"])
    result = _substitute(text, active) if active else {"text": text, "changes": []}
    return dict(result, revision=revision, approvedCount=len(active))
