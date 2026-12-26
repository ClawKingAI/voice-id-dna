"""On-device paired reviews. Send each account only its own anonymous view."""

from contextlib import closing, contextmanager
from datetime import datetime, timezone
from difflib import SequenceMatcher
import json
import os
from pathlib import Path
import re
import secrets
import sqlite3
from statistics import median

from . import feedback
from .blind import _INVALID

_SIDES = ("A", "B")
_WORD = re.compile(r"\w+(?:[’']\w+)*")
_SAMPLE = {
    "brief": "Invite neighbors to a free pottery workshop on Saturday at 10 a.m. Bring an apron.",
    "names": ["Notice", "Personal invitation"],
    "drafts": [
        "Our free pottery workshop begins Saturday at 10 a.m. Please bring an apron.",
        "Come get your hands in clay with us this Saturday at 10 a.m. The workshop is free. Bring an apron!",
    ],
}
_SCHEMA = """
CREATE TABLE IF NOT EXISTS pairs (
    id TEXT PRIMARY KEY, context TEXT, demo INTEGER, creator TEXT,
    created TEXT, kind TEXT, brief TEXT, names TEXT, drafts TEXT
);
CREATE TABLE IF NOT EXISTS assignments (
    pair TEXT, actor TEXT, first INTEGER, decision TEXT, PRIMARY KEY(pair, actor)
);
"""


def _check(valid, message):
    if not valid:
        raise ValueError(message)


def _now():
    return datetime.now(timezone.utc).isoformat()


def _field(value, size, field):
    _check(isinstance(value, str) and 0 < len(value) <= size and value.strip()
           and not _INVALID.search(value), f"Provide {field} in plain text, up to {size:,} characters.")
    return value.replace("\r\n", "\n").replace("\r", "\n")


def _text(value):
    value = _field(value, 12000, "a draft")
    _check(len(feedback._TOKEN.findall(value)) <= 1500, "Limit each draft to 1,500 words and punctuation marks.")
    return value


def _validate_scope(register, demo, actor):
    feedback._register(register)
    _check(type(demo) is bool, "Choose a workspace.")
    _field(actor, 200, "a reviewer ID")


@contextmanager
def _storage(home):
    """Serialize assignment, vote and insert operations across server threads."""
    try:
        path = home / "trials.sqlite3"
        _check(not home.is_symlink() and not path.is_symlink(), "Choose a private, local directory.")
        home.mkdir(mode=0o700, exist_ok=True, parents=True)
        if path.exists():
            _check(path.is_file(), "Choose a regular review file.")
        else:
            try:
                os.close(os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600))
            except FileExistsError:
                _check(path.is_file() and not path.is_symlink(), "Choose a regular review file.")
        with closing(sqlite3.connect(path)) as db, db:
            db.row_factory = sqlite3.Row
            db.executescript(_SCHEMA)
            db.execute("BEGIN IMMEDIATE")
            yield db
    except (OSError, sqlite3.Error, json.JSONDecodeError):
        raise ValueError("Unable to open or save local comparisons. Check the private workspace.") from None


def _prepare(home, register, demo, actor, body):
    kind = body.get("kind")
    _check(kind in ("policy", "sample", "custom"), "Choose how to prepare two drafts.")
    source = _SAMPLE if kind == "sample" else body
    brief = _field(source.get("brief"), 1500, "the common brief").strip()
    if kind == "policy":
        from . import studio
        original = _text(body.get("original"))
        preview = studio.action(home, register, demo, "preview", {"text": original}, actor)
        _check(preview["text"].strip() != original.strip(),
               "No approved edits change this draft. Try another draft or paste two versions.")
        source = {"names": ["Original", "With approved edits"], "drafts": [original, preview["text"]]}
    for key in ("names", "drafts"):
        _check(isinstance(source.get(key), list) and len(source[key]) == 2, "Supply two names and two drafts.")
    names = [_field(n, 64, "a version name").strip() for n in source["names"]]
    _check(all(n.isprintable() for n in names) and names[0].casefold() != names[1].casefold(),
           "Use two different one-line version names.")
    drafts = [_text(d) for d in source["drafts"]]
    _check(drafts[0].strip() != drafts[1].strip(), "These drafts are identical. Provide two different versions.")
    trial = secrets.token_hex(16)
    with _storage(home) as db:
        db.execute("INSERT INTO pairs VALUES (?,?,?,?,?,?,?,?,?)",
                   (trial, register, demo, actor, _now(), kind, brief, json.dumps(names), json.dumps(drafts)))
    return {"id": trial}


def _assign(db, pair, actor):
    """Randomize the first reader in each block of two. Separate the author's seat."""
    order = secrets.randbelow(2)
    if pair["creator"] != actor:
        rows = db.execute("SELECT first FROM assignments WHERE pair=? AND actor<>? ORDER BY rowid",
                          (pair["id"], pair["creator"])).fetchall()
        if len(rows) % 2:
            order = 1 - rows[-1]["first"]
    db.execute("INSERT INTO assignments VALUES (?,?,?,NULL)", (pair["id"], actor, order))
    return order


def _ordered(encoded, first):
    values = json.loads(encoded)
    return {"A": values[first], "B": values[1-first]}


def _diff(before, after):
    """Count aligned word substitutions once. Punctuation-only changes cost zero words."""
    source, target = _WORD.findall(before), _WORD.findall(after)
    edits = SequenceMatcher(None, source, target, autojunk=False).get_opcodes()
    spans = [(end - start, b - a) for tag, start, end, a, b in edits if tag != "equal"]
    added = sum(max(0, n - old) for old, n in spans)
    removed = sum(max(0, old - n) for old, n in spans)
    replaced = sum(min(old, n) for old, n in spans)
    return {"added": added, "removed": removed, "replaced": replaced,
            "changed": added + removed + replaced}


def _review(original, review):
    _check(isinstance(review, dict), "Review both drafts.")
    publish, ms = review.get("publish"), review.get("ms")
    _check(publish in ("as_is", "edited", "no"), "Answer the publication question for both drafts.")
    _check(type(ms) is int and 0 <= ms <= 86400000, "Check the editing time for both drafts.")
    text = _text(review.get("text"))
    _check(publish != "edited" or text != original, "Make the edits you would publish or choose As is.")
    _check(publish != "as_is" or text == original, "This draft changed. Choose After edits or restore it.")
    return {"text": text, "publish": publish, "ms": ms, **_diff(original, text)}


def _decision(pair, body, actor):
    pick, familiar = body.get("pick"), body.get("familiar", False)
    _check(type(familiar) is bool, "Check the familiarity response.")
    _check(pick in ("A", "B", "tie", "neither"), "Choose a draft, Equally good or Neither.")
    reason = _field(body.get("reason"), 2000, "a reason").strip()
    source = body.get("reviews")
    _check(isinstance(source, dict) and set(source) == set(_SIDES), "Review both versions.")
    drafts = _ordered(pair["drafts"], pair["first"])
    reviews = {side: _review(drafts[side], source[side]) for side in _SIDES}
    usable = {side for side in _SIDES if reviews[side]["publish"] != "no"}
    _check(pick in usable or (pick == "tie" and len(usable) == 2) or (pick == "neither" and not usable),
           "Choose a version you would publish. Choose Neither if both answers are No.")
    excluded = bool(pair["demo"] or pair["kind"] == "sample" or pair["creator"] == actor or familiar)
    return {"pick": pick, "reason": reason, "reviews": reviews, "recorded": _now(),
            "familiar": familiar, "excluded": excluded}


def _summarize(rows):
    reviews = [decision["reviews"][key] for decision, key in rows]
    return {
        "picks": sum(decision["pick"] == key for decision, key in rows),
        **{choice: sum(r["publish"] == choice for r in reviews) for choice in ("as_is", "edited", "no")},
        "median_words": median(r["changed"] for r in reviews) if reviews else None,
        "median_ms": median(r["ms"] for r in reviews) if reviews else None,
    }


def _result(db, pair, own):
    """Convert others' judgments to the viewer's lettering without sharing private notes."""
    records = db.execute("SELECT first, decision FROM assignments WHERE pair=? AND decision IS NOT NULL",
                         (pair["id"],))
    votes = [(row["first"], json.loads(row["decision"])) for row in records]
    included = [(first, d) for first, d in votes if not d["excluded"]]
    first = pair["first"]
    def side_stats(index):
        rows = [(v, _SIDES[index if order == first else 1-index]) for order, v in included]
        return _summarize(rows)
    stats = {"votes": len(included), "A": side_stats(0), "B": side_stats(1),
             **{p: sum(v["pick"] == p for _, v in included) for p in ("tie", "neither")}}
    return {**own, "names": _ordered(pair["names"], first), "stats": stats}


def _vote(db, register, demo, actor, body):
    trial = _field(body.get("id"), 32, "a comparison ID")
    pair = db.execute("""SELECT p.*, a.first, a.decision FROM pairs p JOIN assignments a
                       ON a.pair=p.id WHERE p.context=? AND p.demo=? AND p.id=? AND a.actor=?""",
                      (register, demo, trial, actor)).fetchone()
    _check(pair is not None, "Open the comparison in your own account before voting.")
    _check(pair["decision"] is None, "Your vote is already saved. Reload to view your result.")
    decision = _decision(pair, body, actor)
    db.execute("UPDATE assignments SET decision=? WHERE pair=? AND actor=? AND decision IS NULL",
               (json.dumps(decision), trial, actor))
    return {"id": trial, "result": _result(db, pair, decision)}


def state(home: Path, register: str, demo: bool, actor: str) -> dict:
    """No source labels, ordering key or group results before this account votes."""
    _validate_scope(register, demo, actor)
    items = []
    with _storage(home) as db:
        pairs = db.execute("""SELECT p.*, a.first, a.decision FROM pairs p LEFT JOIN assignments a
                           ON a.pair=p.id AND a.actor=? WHERE p.context=? AND p.demo=? ORDER BY p.rowid DESC""",
                           (actor, register, demo)).fetchall()
        for pair in pairs:
            first = pair["first"] if pair["first"] is not None else _assign(db, pair, actor)
            result = _result(db, pair, json.loads(pair["decision"])) if pair["decision"] else None
            items.append({"id": pair["id"], "brief": pair["brief"], "created": pair["created"],
                          "kind": "sample" if pair["kind"] == "sample" else "blind",
                          "self": pair["creator"] == actor,
                          "drafts": _ordered(pair["drafts"], first), "result": result})
    reviewed = sum(i["result"] is not None for i in items)
    return {"items": items, "voting": len(items) - reviewed, "reviewed": reviewed}


def action(home: Path, register: str, demo: bool, op: str, body: dict, actor: str) -> dict:
    _validate_scope(register, demo, actor)
    _check(isinstance(body, dict), "Supply the comparison details.")
    if op == "compare":
        return _prepare(home, register, demo, actor, body)
    _check(op == "vote", "Unknown comparison action.")
    with _storage(home) as db:
        return _vote(db, register, demo, actor, body)
