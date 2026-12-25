"""Propose private editing preferences from recurring changes to the owner's drafts."""

from collections import defaultdict, deque
from itertools import islice
from difflib import SequenceMatcher
import json
from pathlib import Path
import re


_REGISTER = re.compile(r"[a-z][a-z0-9_-]{0,39}")
_TOKEN = re.compile(r"[\w]+(?:['’]\w+)*|[^\s\w]")
_CONTROL = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f\ud800-\udfff]")
_COUNTS = {"pairs", "duplicates", "unchanged", "other_register"}
_MAX_BYTES = 4 * 1024 * 1024
_MAX_TOKENS = 1500
_MAX_EDITS = 10000


def _require(valid, message="Invalid edit policy. Review the original suggestions."):
    if not valid:
        raise ValueError(message)


def _register(name):
    _require(isinstance(name, str) and _REGISTER.fullmatch(name), "Invalid register.")


def _keys(items):
    return tuple(m.group().casefold().replace("’", "'") for m in items)


def _unique_fields(items):
    _require(len(dict(items)) == len(items))
    return dict(items)


def _parts(text):
    _require(isinstance(text, str) and text.strip() and not _CONTROL.search(text))
    matches = tuple(islice(_TOKEN.finditer(text), _MAX_TOKENS + 1))
    _require(len(matches) <= _MAX_TOKENS)
    return matches


def _records(path):
    try:
        _require(isinstance(path, Path) and not path.is_symlink() and path.is_file(),
                 "Select a regular edits file.")
        with path.open("rb") as stream:
            data = stream.read(_MAX_BYTES + 1)
        _require(len(data) <= _MAX_BYTES, "Edits file exceeds 4 MiB.")
        lines = data.decode("utf-8-sig").split("\n")
    except (OSError, UnicodeError):
        raise ValueError("Cannot read edits as UTF-8.") from None
    for line, raw in enumerate(lines, 1):
        if not raw.strip():
            continue
        try:
            row = json.loads(raw, object_pairs_hook=_unique_fields)
            _require(isinstance(row, dict) and set(row) == {"register", "before", "after"})
            _register(row["register"])
            before, after = _parts(row["before"]), _parts(row["after"])
        except (ValueError, RecursionError):
            raise ValueError(f"Invalid edit at line {line}. Check fields and size.") from None
        yield line, row["register"], before, after


def _phrase(value):
    return (isinstance(value, str) and 1 <= len(value) <= 120 and value.isprintable()
            and value == value.strip() and len(_TOKEN.findall(value)) <= 12
            and any(c.isalpha() for c in value))


def _span(matches):
    if not matches:
        return ""
    literal = matches[0].string[matches[0].start():matches[-1].end()]
    return " ".join(literal.split())


def _changes(pair, before, after):
    for kind, i, j, a, b in SequenceMatcher(None, *pair, autojunk=False).get_opcodes():
        if kind not in {"replace", "delete"}:
            continue
        old, new = _span(before[i:j]), _span(after[a:b])
        if _phrase(old) and (not new or _phrase(new)):
            yield (pair[0][i:j], pair[1][a:b]), (old, new)


def learn(path: Path, register: str) -> dict:
    """Require two different pairs. Multiple occurrences within one pair count once."""
    _register(register)
    seen, counts, edits = set(), dict.fromkeys(sorted(_COUNTS), 0), defaultdict(dict)
    for line, context, before, after in _records(path):
        _require(sum(counts.values()) < _MAX_EDITS, "Use up to 10,000 pairs.")
        pair = (_keys(before), _keys(after))
        if context != register:
            counts["other_register"] += 1
        elif pair[0] == pair[1]:
            counts["unchanged"] += 1
        elif pair in seen:
            counts["duplicates"] += 1
        else:
            seen.add(pair)
            counts["pairs"] += 1
            for key, change in _changes(pair, before, after):
                edits[key].setdefault(line, change)
    _require(counts["pairs"] + counts["unchanged"], "No edits found for this register.")
    rules = []
    for observations in edits.values():
        if len(observations) >= 2:
            old, new = next(iter(observations.values()))
            rules.append({"phrase": old, "replacement": new, "support": len(observations),
                          "evidence_lines": list(observations), "approved": False})
    rules.sort(key=lambda rule: (-rule["support"], rule["phrase"], rule["replacement"]))
    return {"version": 1, "register": register, "counts": counts, "rules": rules}


def _validated_rule(rule, counts):
    _require(isinstance(rule, dict) and set(rule) == {
        "phrase", "replacement", "support", "evidence_lines", "approved"})
    _require(type(rule["approved"]) is bool and _phrase(rule["phrase"]))
    _require(rule["replacement"] == "" or _phrase(rule["replacement"]))
    lines = rule["evidence_lines"]
    _require(isinstance(lines, list) and type(rule["support"]) is int)
    _require(2 <= len(lines) == rule["support"] <= counts["pairs"])
    _require(all(type(n) is int and n > 0 for n in lines) and lines == sorted(set(lines)))
    key = _keys(_TOKEN.finditer(rule["phrase"]))
    replacement = _keys(_TOKEN.finditer(rule["replacement"]))
    _require(key != replacement)
    return key


def _approved(policy, register):
    _register(register)
    _require(isinstance(policy, dict) and set(policy) == {"version", "register", "rules", "counts"})
    _require(type(policy["version"]) is int and policy["version"] == 1)
    _require(policy["register"] == register, "Edit policy belongs to a different register.")
    counts = policy["counts"]
    _require(isinstance(counts, dict) and set(counts) == _COUNTS)
    _require(all(type(n) is int and n >= 0 for n in counts.values()))
    _require(sum(counts.values()) <= _MAX_EDITS and isinstance(policy["rules"], list))
    active = {}
    for rule in policy["rules"]:
        key = _validated_rule(rule, counts)
        if rule["approved"]:
            _require(key not in active, "Approve only one change per phrase.")
            active[key] = rule
    return active


def _message(rule):
    old = json.dumps(rule["phrase"], ensure_ascii=False)
    if not rule["replacement"]:
        return f"Remove {old} when the meaning is unchanged."
    new = json.dumps(rule["replacement"], ensure_ascii=False)
    return f"Prefer {new} to {old} when the meaning is unchanged."


def approved_guidance(policy: dict, register: str) -> list[str]:
    """Private prompt text with approved preferences only."""
    return [_message(rule) for rule in _approved(policy, register).values()]


def _windows(text, width):
    """Keep only enough tokens for the longest approved phrase."""
    matches = _TOKEN.finditer(text)
    window = deque(islice(matches, width))
    line, previous, line_start = 1, 0, 0
    while window:
        start = window[0].start()
        newline = text.rfind("\n", previous, start)
        if newline >= 0:
            line += text.count("\n", previous, start)
            line_start = newline + 1
        yield _keys(window), line, start - line_start + 1
        previous = start
        window.popleft()
        if following := next(matches, None):
            window.append(following)


def check_rules(policy: dict, text: str, register: str) -> list[dict]:
    """Locate literal token sequences. Suggestions never modify a draft."""
    active = _approved(policy, register)
    _require(isinstance(text, str) and len(text) <= _MAX_BYTES and not _CONTROL.search(text),
             "Supply a text draft up to 4 million characters.")
    if not active:
        return []
    sizes = sorted({len(k) for k in active}, reverse=True)
    hits = []
    for words, line, column in _windows(text, sizes[0]):
        for size in sizes:
            if size > len(words):
                continue
            rule = active.get(words[:size])
            if not rule:
                continue
            _require(len(hits) < 10000, "Over 10,000 rule matches. Check a shorter draft.")
            hits.append({"phrase": rule["phrase"], "replacement": rule["replacement"],
                         "line": line, "column": column, "message": _message(rule)})
    return hits
