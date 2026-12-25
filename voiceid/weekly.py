"""Local revision history and explicit review for one writer and register."""

from collections import defaultdict
from collections.abc import Iterable
from contextlib import contextmanager
from datetime import datetime, timezone
from hashlib import sha256
import json
import os
from pathlib import Path
import tempfile
from uuid import uuid4

from . import feedback

_LIMIT = 32 * 1024 * 1024
_INVALID = "Invalid weekly state. Restore a trusted backup of the private directory."
_STALE = "No matching proposal. Run weekly again and review the current evidence."


def _require(ok, message=_INVALID):
    if not ok:
        raise ValueError(message)


def _encoded(value):
    return json.dumps(value, sort_keys=True, ensure_ascii=False, allow_nan=False).encode()


def _digest(value):
    return sha256(_encoded(value)).hexdigest()


def _regular(path):
    _require(not path.is_symlink() and (not path.exists() or path.is_file()),
             "Select a private folder with regular files, without symlinks.")


def _acquire(fd):
    try:
        if os.name == "nt":
            import msvcrt
            msvcrt.locking(fd, msvcrt.LK_NBLCK, 1)
        else:
            import fcntl
            fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError:
        raise ValueError("Private directory is busy or does not support locking.") from None


@contextmanager
def locked(home: Path):
    """Serialize related commands. Closing the handle releases the OS lock."""
    _require(isinstance(home, Path) and not home.is_symlink(), "Use a private directory.")
    home.mkdir(parents=True, exist_ok=True, mode=0o700)
    path = home / ".weekly.lock"
    _regular(path)
    with os.fdopen(os.open(path, os.O_RDWR | os.O_CREAT | getattr(os, "O_NOFOLLOW", 0),
                           0o600), "r+b") as handle:
        _acquire(handle.fileno())
        yield


def _store(home, state):
    data = _encoded({"state": state, "checksum": _digest(state)})
    _require(len(data) <= _LIMIT, "Weekly history exceeds 32 MiB. Archive it and start a new folder.")
    with _stage(home / "weekly.json", data):
        pass


@contextmanager
def _stage(path, data):
    _regular(path)
    fd, name = tempfile.mkstemp(dir=path.parent)
    try:
        with os.fdopen(fd, "wb") as out:
            out.write(data)
            out.flush()
            os.fsync(out.fileno())
        yield Path(name)
        os.replace(name, path)
    finally:
        Path(name).unlink(missing_ok=True)


def _empty(register):
    feedback._register(register)
    return {"version": 1, "register": register,
            "counts": {name: 0 for name in sorted(feedback._COUNTS)}, "rules": []}


def _latest(state):
    if state["history"]:
        return state["history"][-1]
    return {"policy": _empty(state["register"]), "parent": None, "suppressed": {},
            "length": 0, "prefix": sha256(b"").hexdigest()}


def _load(home, register=None):
    path = home / "weekly.json"
    _regular(path)
    if not path.exists():
        _require(register is not None, "Run weekly for this directory first.")
        return {"desk": uuid4().hex, "register": register, "history": [], "pending": None}
    try:
        with path.open("rb") as src:
            data = src.read(_LIMIT + 1)
        _require(len(data) <= _LIMIT)
        doc = json.loads(data.decode())
        state = doc["state"]
        _require(doc["checksum"] == _digest(state))
        _require(set(state) == {"desk", "register", "history", "pending"})
        _require(isinstance(state["history"], list))
        feedback.approved_guidance(_latest(state)["policy"], state["register"])
    except (ValueError, TypeError, KeyError, RecursionError, IndexError):
        raise ValueError(_INVALID) from None
    _require(register is None or register == state["register"],
             "Use a separate private directory for each register.")
    return state


def active(home: Path) -> dict:
    """Read only the last owner-approved policy. Pending rules stay private."""
    with locked(home):
        return _latest(_load(home))["policy"]


def _source(home, latest):
    path = home / "edits.jsonl"
    _regular(path)
    data = b""
    if path.exists():
        with path.open("rb") as src:
            data = src.read(feedback._MAX_BYTES + 1)
    _require(len(data) <= feedback._MAX_BYTES, "Edits file exceeds 4 MiB.")
    _require(sha256(data[:latest["length"]]).hexdigest() == latest["prefix"],
             "Reviewed edits changed. Restore the append-only log or start a new folder.")
    return data


def _key(phrase):
    return feedback._keys(feedback._TOKEN.finditer(phrase))


def _rule_id(rule):
    return _digest([_key(rule["phrase"]), _key(rule["replacement"])])[:16]


def _replay(data, register, rules):
    """Check each distinct pair without joining words across separate examples."""
    keys = {_key(r["phrase"]) for r in rules}
    sizes = sorted({len(k) for k in keys})
    seen, drafts, finals = set(), defaultdict(list), defaultdict(list)
    for line, raw in enumerate(data.decode("utf-8-sig").split("\n"), 1):
        if not raw.strip():
            continue
        row = json.loads(raw)
        if row["register"] != register:
            continue
        pair = (_key(row["before"]), _key(row["after"]))
        signature = _digest(pair)
        if signature in seen:
            continue
        seen.add(signature)
        for words, hits in zip(pair, (drafts, finals)):
            found = {words[i:i + n] for n in sizes for i in range(len(words) - n + 1)
                     if words[i:i + n] in keys}
            for key in found:
                hits[key].append(line)
    return len(seen), drafts, finals


def correct(home: Path, register: str, before: str, after: str) -> dict:
    """Append one validated pair, expiring old proposals before swapping the log."""
    feedback._register(register)
    try:
        feedback._parts(before)
        feedback._parts(after)
    except ValueError:
        raise ValueError("Use nonempty plain text of up to 1,500 tokens per revision.") from None
    with locked(home):
        state = _load(home, register)
        data = _source(home, _latest(state))
        log = data + (b"\n" if data and not data.endswith(b"\n") else b"")
        row = _encoded({"register": register, "before": before, "after": after})
        with _stage(home / "edits.jsonl", log + row + b"\n") as staged:
            counts = feedback.learn(staged, register)["counts"]
            _require(_source(home, _latest(state)) == data, _STALE)
            _store(home, {**state, "pending": None})
        return {"register": register, "revision": len(state["history"]),
                "counts": counts, "line": log.count(b"\n") + 1}


def _report(home, state):
    register, history = state["register"], state["history"]
    latest = _latest(state)
    data = _source(home, latest)
    edits = feedback.learn(home / "edits.jsonl", register) if data.strip() else _empty(register)
    _require(_source(home, latest) == data, _STALE)
    approved = latest["policy"]["rules"]
    checked, drafts, conflicts = _replay(data, register, approved + edits["rules"])
    active_keys = {_key(r["phrase"]) for r in approved}
    rules = [{**r, "id": _rule_id(r), "before_lines": drafts[_key(r["phrase"])],
              "conflicts": conflicts[_key(r["phrase"])]}
             for r in edits["rules"] if _key(r["phrase"]) not in active_keys
             and r["support"] > latest["suppressed"].get(_rule_id(r), 0)]
    alerts = [{"phrase": r["phrase"], "lines": conflicts[_key(r["phrase"])]}
              for r in approved if conflicts[_key(r["phrase"])]]
    report = {"register": register, "revision": len(history), "rules": rules,
              "counts": edits["counts"], "checked_finals": checked, "active_conflicts": alerts}
    source = {"prefix": sha256(data).hexdigest(), "length": len(data)}
    key = _digest([state["desk"], report, source, history]) if rules or alerts else None
    if alerts and not rules:
        report = {**report, "conflict_snapshot": key}
    return {**report, "candidate_id": key if rules else None}, source


def run(home: Path, register: str) -> dict:
    """Recompute the pending proposal. Never advance the policy on a timer."""
    feedback._register(register)
    with locked(home):
        state = _load(home, register)
        report, _ = _report(home, state)
        if state["pending"] != report:
            _store(home, {**state, "pending": report})
        return report


def _record(home, state, event):
    history = [*state["history"], {**event, "at_utc": datetime.now(timezone.utc).isoformat()}]
    feedback.approved_guidance(event["policy"], state["register"])
    _store(home, {**state, "history": history, "pending": None})
    return {"register": state["register"], "revision": len(history), "policy": event["policy"]}


def _approved(rule):
    fields = ("phrase", "replacement", "support", "evidence_lines")
    return {**{name: rule[name] for name in fields}, "approved": True}


def _current(home, state, candidate_id):
    pending = state["pending"]
    _require(pending and candidate_id == pending["candidate_id"], _STALE)
    report, source = _report(home, state)
    _require(report == pending, _STALE)
    return report, source


def evidence(home: Path, candidate_id: str | None, lines: Iterable[int]) -> dict[int, dict]:
    """Read only the current review's referenced examples in this register."""
    with locked(home):
        state = _load(home)
        report, source = _current(home, state, candidate_id)
        allowed = {n for rule in report["rules"] for field in
                   ("evidence_lines", "before_lines", "conflicts") for n in rule[field]}
        allowed.update(n for alert in report["active_conflicts"] for n in alert["lines"])
        _require(isinstance(lines, Iterable), "Select numbered examples for this review.")
        requested = set()
        for n in lines:
            _require(type(n) is int and n in allowed, "Select only examples listed in this review.")
            requested.add(n)
        data = _source(home, _latest(state))
        _require(sha256(data).hexdigest() == source["prefix"], _STALE)
        rows = data.decode("utf-8-sig").split("\n")
        return {n: json.loads(rows[n - 1]) for n in sorted(requested)}


def _choices(rules, decisions, allow_defer):
    _require(type(allow_defer) is bool and isinstance(decisions, dict)
             and set(decisions) == {r["id"] for r in rules}
             and all(type(v) is bool or (allow_defer and v is None) for v in decisions.values()),
             "Provide a valid choice for every proposed rule ID, without extras.")
    _require(not any(r["conflicts"] and decisions[r["id"]] is True for r in rules),
             "A rule that flags previously approved wording cannot be approved.")
    approved = [_approved(r) for r in rules if decisions[r["id"]] is True]
    rejected = {r["id"]: r["support"] for r in rules if decisions[r["id"]] is False}
    return approved, rejected


def review(home: Path, candidate_id: str, decisions: dict[str, bool | None],
           *, allow_defer: bool = False) -> dict:
    """Promote only explicit approvals against the evidence the owner saw."""
    with locked(home):
        state = _load(home)
        _require(candidate_id, _STALE)
        report, source = _current(home, state, candidate_id)
        accepted, rejected = _choices(report["rules"], decisions, allow_defer)
        counts = {"approved": len(accepted), "rejected": len(rejected),
                  "deferred": sum(v is None for v in decisions.values())}
        last = _latest(state)
        if not accepted and not rejected:
            return {**counts, "register": state["register"], "revision": len(state["history"]),
                    "policy": last["policy"]}
        policy = {**last["policy"], "counts": report["counts"],
                  "rules": last["policy"]["rules"] + accepted} if accepted else last["policy"]
        event = {**source, "action": "review", "candidate_id": candidate_id, "decisions": decisions,
                 "policy": policy, "suppressed": {**last["suppressed"], **rejected},
                 "parent": len(state["history"]) if accepted else last["parent"]}
        return {**_record(home, state, event), **counts}


def rollback(home: Path, *, expected_revision: int | None = None) -> dict:
    """Restore the policy before the last approval, keeping its decision record."""
    with locked(home):
        state = _load(home)
        last = _latest(state)
        if expected_revision is not None:
            _require(type(expected_revision) is int and expected_revision == len(state["history"]),
                     "The policy changed. Review the latest revision before rolling it back.")
        index = last["parent"]
        _require(index is not None, "No earlier approval to restore.")
        previous = _latest({**state, "history": state["history"][:index]})
        removed = {_rule_id(r): r["support"] for r in last["policy"]["rules"]
                   if r not in previous["policy"]["rules"]}
        event = {"action": "rollback", "parent": previous["parent"], "restored": index,
                 "policy": previous["policy"], "suppressed": {**last["suppressed"], **removed},
                 "prefix": last["prefix"], "length": last["length"]}
        return _record(home, state, event)
