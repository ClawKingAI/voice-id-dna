"""Document-level rhetorical cues and phrase evidence for one training register."""

from __future__ import annotations

from collections.abc import Iterable
import re

from .metrics import sentences, tokens

_LIMIT = 40_000
_CONTACT = re.compile(
    r"[@#]|(?:https?|tel|mailto):|(?:\w|-)\.[a-z]{2,}\b|\d[\d\s().+-]{4,}\d",
    re.IGNORECASE,
)
_DIRECTIVES = frozenset(
    "approve assign avoid change charge confirm decline delay finish follow get hold include "
    "join limit make offer plan remove replace request reserve return review schedule select "
    "add ask begin bring build call check choose come compare consider create do find give go "
    "imagine keep leave let listen look make meet move notice open pause pick put read remember "
    "reply save see send set share show start stay stop take tell think try use visit wait watch "
    "write".split()
)
_PAST = frozenset(
    "asked began brought built called came changed decided discovered felt finally first found "
    "gave got had heard kept knew learned left lost made met needed noticed once opened pulled "
    "read realized remember said sat saw spent started thought told took tried used walked was "
    "went were worked wrote".split()
)
_FILLER = frozenset("a an as at by for from in of on or the to with and".split())
# Text for the portable guide comes only from these constants and integer counts.
_DEVICES = {
    "question": ("a question", "pose a genuine question the reader can engage with"),
    "anecdote": ("a first-person recollection", "use a personal example only if the brief supplies one"),
    "contrast": ("a contrast", "show the reader where an expectation changes"),
    "example": ("an example", "ground the point in a specific example from the brief"),
    "explanation": ("an explanation", "explain the reason behind the point"),
    "condition": ("a condition", "say when the advice applies"),
    "imperative": ("an action cue", "name one concrete action"),
    "address": ("direct reader address", "speak directly to the reader"),
    "future": ("a future action cue", "name a next step without inventing a commitment"),
    "statement": ("an unclassified statement", "state the main observation plainly"),
}


def _device(part: str, words: list[str]) -> str:
    lead = words[0]
    pair = tuple(words[:2])
    tail = part.rstrip("\"'”’)}]")
    if "?" in tail[len(tail.rstrip(".?!…")):]:
        return "question"
    if lead in {"but", "yet", "still", "however", "instead", "although", "nevertheless"}:
        return "contrast"
    if lead in {"because", "therefore", "thus"} or pair in {
        ("that's", "why"), ("this", "means"), ("the", "reason"),
    }:
        return "explanation"
    if pair in {("for", "example"), ("for", "instance"), ("say", "you")}:
        return "example"
    if lead in {"if", "unless", "whenever"}:
        return "condition"
    if (lead in {"i", "we"} and any(w in _PAST for w in words[1:4])) or (
        lead in {"yesterday", "once", "when"} and {"i", "we"}.intersection(words[1:6])
    ):
        return "anecdote"
    if lead in _DIRECTIVES or lead == "please" and len(words) > 1 and words[1] in _DIRECTIVES:
        return "imperative"
    if "will" in words[1:7] or lead in {"we'll", "i'll", "they'll", "you'll"}:
        return "future"
    if lead in {"you", "your", "you've", "you're", "you'll", "you'd"}:
        return "address"
    return "statement"


def _grams(words: list[str]) -> Iterable[tuple[str, ...]]:
    run = 0
    for i, word in enumerate(words):
        if len(word) > 32 or not word.replace("'", "").replace("-", "").isalpha():
            run = 0
            continue
        run += 1
        for size in range(2, min(run, 4) + 1):
            phrase = tuple(words[i + 1 - size:i + 1])
            if not _FILLER.issuperset(phrase):
                yield phrase


class _Evidence:
    """Count a pattern once per document, retaining at most three source locations."""

    def __init__(self) -> None:
        self.counts: dict[tuple[str, ...], int] = {}
        self.examples: dict[tuple[str, ...], list[dict]] = {}
        self.pruned = False

    def add(self, pattern: tuple[str, ...], doc: str, start: int, end: int) -> None:
        if pattern not in self.counts and len(self.counts) >= _LIMIT:
            # Bounded heavy-hitter pass. Survivors get an exact second count.
            floor = min(self.counts.values())
            self.counts = {p: n - floor for p, n in self.counts.items() if n > floor}
            self.examples = {}
            self.pruned = True
            return
        self.counts[pattern] = self.counts.get(pattern, 0) + 1
        if not self.pruned and self.counts[pattern] <= 3:
            self.examples.setdefault(pattern, []).append({
                "id": doc, "sentence": start, "end_sentence": end,
            })

    def ranked(self, *, phrases: bool = False) -> list[dict]:
        result = []
        chosen = []
        keys = sorted(self.counts, key=lambda p: (-self.counts[p], -len(p), p))
        for pattern in keys:
            n = self.counts[pattern]
            if n < 2:
                break
            if phrases and any(n == self.counts[p] and _inside(pattern, p) for p in chosen):
                continue
            signal = {"phrase": " ".join(pattern)} if phrases else {"pattern": list(pattern)}
            result.append({**signal, "support": n, "examples": self.examples[pattern]})
            chosen.append(pattern)
            if len(result) >= 12:
                break
        return result


def _inside(short: tuple, long: tuple) -> bool:
    return any(long[i:i + len(short)] == short for i in range(len(long) - len(short) + 1))


def _scan(text: str, candidates: set | None = None) -> tuple[list[str], dict, int]:
    devices = []
    phrases = {}
    screened = 0
    for line in text.splitlines():
        exclude = bool(_CONTACT.search(line))
        screened += int(exclude)
        for part in sentences(line):
            words = tokens(part)
            devices.append(_device(part, words))
            if not exclude:
                for gram in _grams(words):
                    if candidates is None or gram in candidates:
                        phrases.setdefault(gram, len(devices))
    return devices, phrases, screened


def _sequences(moves: list[str], doc: str, table: _Evidence) -> None:
    seen = set()
    for index in range(len(moves)):
        for size in (2, 3):
            pattern = tuple(moves[index:index + size])
            if len(pattern) != size or pattern in seen or set(pattern) == {"statement"}:
                continue
            table.add(pattern, doc, index + 1, index + size)
            seen.add(pattern)


def _validated(rows: list[dict]) -> list[dict]:
    seen = set()
    registers = set()
    for row in rows:
        if (not isinstance(row, dict) or not isinstance(row.get("text"), str)
                or not isinstance(row.get("id"), str) or not row["id"].strip()
                or row["id"] in seen or row.get("role", "train") != "train"
                or not isinstance(row.get("register", ""), str)):
            raise ValueError("Use training documents with unique string IDs and writing.")
        registers.add(row.get("register", ""))
        seen.add(row["id"])
    if len(registers) > 1:
        raise ValueError("Build each register separately.")
    return sorted(rows, key=lambda row: row["id"])


def signature(rows: list[dict]) -> dict:
    """Extract private, JSON-compatible evidence. Supply deduplicated training rows."""
    ordered = _validated(rows)
    openings, closings, sequences, phrases = (_Evidence() for _ in range(4))
    screened = 0
    for row in ordered:
        doc = row["id"]
        moves, grams, skipped = _scan(row["text"])
        if not moves:
            raise ValueError("Each signature sample must contain at least one word.")
        screened += skipped
        openings.add((moves[0],), doc, 1, 1)
        closings.add((moves[-1],), doc, len(moves), len(moves))
        _sequences(moves, doc, sequences)
        for gram, index in grams.items():
            phrases.add(gram, doc, index, index)
    pruned = phrases.pruned
    if pruned:
        candidates = set(phrases.counts)
        phrases = _Evidence()
        for row in ordered:
            _, grams, _ = _scan(row["text"], candidates)
            for gram, index in grams.items():
                phrases.add(gram, row["id"], index, index)
    return {
        "documents": len(ordered),
        "openings": openings.ranked(), "closings": closings.ranked(),
        "sequences": sequences.ranked(), "phrases": phrases.ranked(phrases=True),
        "phrase_candidates_pruned": pruned, "phrase_lines_screened": screened,
    }


def _known(item: dict) -> bool:
    return (type(item["support"]) is int and bool(item["pattern"])
            and all(label in _DEVICES for label in item["pattern"]))


def safe_moves(result: dict) -> list[str]:
    """Export editorial suggestions with counts, without copying private source text."""
    n = result["documents"]
    if type(n) is not int or n < 3:
        return []
    lines = []
    threshold = max(2, (n + 3) // 4)
    chosen = []
    for key, placement in (("openings", "open"), ("closings", "close"), ("sequences", "")):
        for item in result[key]:
            if not _known(item) or not threshold <= item["support"] <= n:
                continue
            pattern = tuple(item["pattern"])
            if len(set(pattern)) < len(pattern) or "statement" in pattern:
                continue
            if any(_inside(pattern, p) or _inside(p, pattern) for p in chosen):
                continue
            count = f"{item['support']} of {n} samples"
            if placement:
                cue, advice = _DEVICES[pattern[0]]
                lines.append(f"{count} {placement} with {cue}. {advice.capitalize()}.")
                break
            steps = [_DEVICES[p][1] for p in pattern]
            lines.append(f"Try this sequence seen in {count}. "
                         + ", then ".join(steps).capitalize() + ".")
            chosen.append(pattern)
            if len(lines) >= 4:
                return lines
    return lines


def _plain(value: str) -> str:
    return "".join(c if c.isalnum() or c in "'-" else " " for c in value[:132]).strip()


def notes(result: dict) -> list[str]:
    """Return private Markdown lines with normalized phrases and sentence locations."""
    output = []
    n = int(result["documents"])
    for key, label, limit in (("openings", "Opening", 2), ("closings", "Closing", 2),
                              ("sequences", "Sequence", 3), ("phrases", "Phrase", 3)):
        for item in result[key][:limit]:
            if key == "phrases":
                device = f"“{_plain(item['phrase'])}”"
            elif _known(item):
                device = " then ".join(_DEVICES[p][0] for p in item["pattern"])
            else:
                continue
            anchors = []
            for example in item["examples"][:3]:
                start, end = int(example["sentence"]), int(example["end_sentence"])
                span = str(start) if start == end else f"{start}–{end}"
                anchors.append(f"{_plain(example['id'])} §{span}")
            output.append(f"{label} · {device} · {int(item['support'])} of {n} · {', '.join(anchors)}")
    return output
