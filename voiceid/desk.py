"""Local editorial desk. Each edit and policy decision needs confirmation."""

from difflib import SequenceMatcher
import json
import os
from pathlib import Path
import sys

from . import feedback, weekly

_FILE_LIMIT = 256 * 1024
_INK = "16;18;27"
_PAPER = "243;241;231"
_LIME = "197;255;82"
_IRIS = "171;154;255"


def _safe(value):
    """Display source material as a single inert line, including bidi controls."""
    return "".join(c if c.isprintable() else ascii(c)[1:-1] for c in str(value))


def _paint(text, color, background=_INK):
    if not sys.stdout.isatty() or "NO_COLOR" in os.environ or os.getenv("TERM") == "dumb":
        return text
    return f"\x1b[38;2;{color};48;2;{background}m{text}\x1b[0m"


def _input(prompt):
    suffix = "  " if sys.stdin.isatty() else "\n"
    return input("  " + prompt + suffix)


def _ask(prompt):
    return _input(prompt).strip().casefold()


def _quote(text):
    return _safe(json.dumps(text, ensure_ascii=False))


def _preview(text):
    if len(text) <= 320:
        return _quote(text)
    return f"{_quote(text[:160])} … [{len(text) - 320} characters omitted] … {_quote(text[-160:])}"


def _read_file(label):
    name = _input(f"{label} file").strip()
    path = Path(name)
    if name.startswith("~/"):
        try:
            path = path.expanduser()
        except RuntimeError:
            raise ValueError("Choose an absolute file path.") from None
    if path.is_symlink() or not path.is_file():
        raise ValueError("Choose a regular UTF-8 file without symlinks.")
    with path.open("rb") as handle:
        data = handle.read(_FILE_LIMIT + 1)
    if len(data) > _FILE_LIMIT:
        raise ValueError("Choose a text file up to 256 KiB.")
    return data.decode("utf-8-sig")


def _add(home, register):
    kind = _ask("[P] Paste two single lines    [F] Read two text files")
    if kind == "p":
        before = _input("Original")
        after = _input("Revision")
    elif kind == "f":
        before = _read_file("Original")
        after = _read_file("Revision")
    else:
        print("  No edit saved.")
        return
    try:
        same = feedback._keys(feedback._parts(before)) == feedback._keys(feedback._parts(after))
    except ValueError:
        raise ValueError("Use plain text of up to 1,500 tokens per side. No edit saved.") from None
    if same:
        print("  No wording change detected. No edit saved.")
        return
    print("  Original   " + _preview(before))
    print("  Revision   " + _preview(after))
    if _ask("Type SAVE to store this pair privately, or press Enter to cancel.") != "save":
        print("  No edit saved.")
        return
    result = weekly.correct(home, register, before, after)
    print(f"  Saved in edits.jsonl on line {result['line']}. No preferences activated.")


def _lines(lines):
    remaining = f" and {len(lines) - 10} more" if len(lines) > 10 else ""
    return ", ".join(map(str, lines[:10])) + remaining


def _snippet(text, tokens, index):
    """Keep a short literal excerpt anchored to a changed or retained token."""
    pos = tokens[index].start() if index < len(tokens) else tokens[-1].end()
    start, end = max(0, pos - 35), min(len(text), pos + 61)
    quoted = _quote(text[start:end])
    if len(quoted) > 200:
        return "[Excerpt hidden because it contains too many control characters.]"
    return ("… " if start else "") + quoted + (" …" if end < len(text) else "")


def _focus(rule, before, after, conflict):
    """Find the actual edit, even when the same wording appears earlier in the pair."""
    source, final = feedback._keys(before), feedback._keys(after)
    phrase = feedback._keys(feedback._TOKEN.finditer(rule["phrase"]))
    replacement = feedback._keys(feedback._TOKEN.finditer(rule.get("replacement", "")))
    opcodes = SequenceMatcher(None, source, final, autojunk=False).get_opcodes()
    if conflict:
        position = next((n for n in range(len(final)) if final[n:n + len(phrase)] == phrase), -1)
        for kind, i, _, a, b in opcodes:
            if a <= position < b:
                return (i + position - a if kind == "equal" else i), position
    else:
        for kind, i, j, a, b in opcodes:
            if kind in {"replace", "delete"} and (source[i:j], final[a:b]) == (phrase, replacement):
                return i, a
    raise ValueError("Evidence changed. Open the latest proposals before deciding.")


def _show_pair(rule, rows, line, conflict=False):
    pair = rows[line]
    before, after = feedback._parts(pair["before"]), feedback._parts(pair["after"])
    i, a = _focus(rule, before, after, conflict)
    label = "Conflict" if conflict else "Edit"
    print(f"  {label} · Line {line}")
    print("    Before  " + _snippet(pair["before"], before, i))
    print("    After   " + _snippet(pair["after"], after, a))


def _excerpts(home, report):
    alerts = report["active_conflicts"][:3]
    lines = {alert["lines"][0] for alert in alerts}
    for rule in report["rules"]:
        lines.update(rule["evidence_lines"][:2])
        lines.update(rule["conflicts"][:1])
    if not lines:
        return {}
    rows = weekly.evidence(home, report["candidate_id"], sorted(lines))
    for alert in alerts:
        print("  Active preference · " + _quote(alert["phrase"]))
        _show_pair(alert, rows, alert["lines"][0], conflict=True)
    return rows


def _decide(rule, position, total, rows):
    print(_paint(f"  Suggestion {position} of {total}  ", _INK, _IRIS))
    print("  Original   " + _quote(rule["phrase"]))
    print("  Preferred  " + (_quote(rule["replacement"]) if rule["replacement"] else "Remove phrase"))
    print(f"  {rule['support']} distinct edits · edits.jsonl lines {_lines(rule['evidence_lines'])}")
    for line in rule["evidence_lines"][:2]:
        _show_pair(rule, rows, line)
    if rule["conflicts"]:
        print("  Conflict with final wording on lines " + _lines(rule["conflicts"]) + ".")
        _show_pair(rule, rows, rule["conflicts"][0], conflict=True)
        answer = _ask("Approval blocked. [R] Reject    [D] Defer this suggestion")
    else:
        answer = _ask("[A] Approve    [R] Reject    [D] Defer this suggestion")
        if answer == "a":
            return True
    if answer == "d":
        print("  Deferred for later review.")
        return None
    if answer == "r":
        return False
    raise ValueError("Review cancelled. No choices saved.")


def _review(home, report):
    rules = report["rules"]
    rows = _excerpts(home, report)
    if not rules:
        print("  No new suggestions. A change needs at least two distinct examples.")
        return
    print("  Decisions stay provisional until confirmed. Enter cancels the whole review.")
    decisions = {rule["id"]: _decide(rule, position, len(rules), rows)
                 for position, rule in enumerate(rules, 1)}
    votes = list(decisions.values())
    if all(vote is None for vote in votes):
        print("  All suggestions deferred. No choices saved.")
        return
    print(f"  Approve {votes.count(True)} · Reject {votes.count(False)} · Defer {votes.count(None)}")
    accepted = {feedback._keys(feedback._TOKEN.finditer(r["phrase"])) for r in rules
                if decisions[r["id"]]}
    if any(decisions[r["id"]] is None and feedback._keys(feedback._TOKEN.finditer(r["phrase"]))
           in accepted for r in rules):
        print("  A deferred alternative stays hidden while that phrase has an active preference.")
    if _ask("Type APPLY to save approvals and rejections, or press Enter to cancel.") != "apply":
        print("  Review cancelled. No choices saved.")
        return
    result = weekly.review(home, report["candidate_id"], decisions, allow_defer=True)
    print(f"  Revision {result['revision']} saved · {result['approved']} approved · "
          f"{result['rejected']} rejected · {result['deferred']} deferred")


def _guidance(home, register):
    instructions = feedback.approved_guidance(weekly.active(home), register)
    if not instructions:
        print("  No active preferences.")
    for index, item in enumerate(instructions, 1):
        print(f"  {index}. {_safe(item)}")


def _undo(home, report):
    _guidance(home, report["register"])
    print("  Restore the policy before the most recent approval. History stays on disk.")
    if _ask("Type UNDO to restore, or press Enter to cancel.") != "undo":
        print("  Current preferences retained.")
        return
    result = weekly.rollback(home, expected_revision=report["revision"])
    print(f"  Previous policy restored in revision {result['revision']}.")


def _menu(report):
    print()
    print(_paint("  VOICE ID DNA  ", _INK, _LIME) +
          _paint(f"  Editorial desk  /  {report['register']}  /  Revision {report['revision']}  ", _PAPER))
    print(f"  {report['counts']['pairs']} distinct edits   ·   "
          f"{report['checked_finals']} finals checked   ·   {len(report['rules'])} pending")
    for alert in report["active_conflicts"]:
        print("  Active conflict · " + _quote(alert["phrase"]) +
              " remains in final wording on lines " + _lines(alert["lines"]) + ".")
    print("\n  [1] Record an edit       [2] Review suggestions")
    print("  [3] Active preferences   [4] Undo last approval    [Q] Quit")
    return _ask("Choose")


def open_desk(home: Path, register: str) -> None:
    """Run the interactive console, refreshing the local report before every action."""
    try:
        while True:
            report = weekly.run(home, register)
            action = _menu(report)
            try:
                if action in ("q", "quit"):
                    return
                if action == "1":
                    _add(home, register)
                elif action == "2":
                    _review(home, report)
                elif action == "3":
                    _guidance(home, register)
                elif action == "4":
                    _undo(home, report)
                else:
                    print("  Choose 1, 2, 3, 4 or Q.")
            except (OSError, UnicodeError):
                print("  File operation failed. Check UTF-8 text and private folder permissions.")
            except ValueError as exc:
                print("  " + _safe(exc))
    except (EOFError, KeyboardInterrupt):
        print("\n  Desk closed. Unconfirmed choices were discarded.")
