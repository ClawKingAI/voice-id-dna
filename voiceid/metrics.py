"""Deterministic, text-free measurements of one English writing sample."""

from __future__ import annotations

import re
import unicodedata
from collections import Counter
from statistics import fmean, pstdev

# Each floor is an editorial tolerance in the metric's units, not a confidence bound.
CATALOG: dict[str, tuple[str, str, float, str, str, str]] = {
    "sentence_words": ("Mean sentence length", "words", 3.0, "Rhythm",
                       "Join related thoughts where one explains the other.",
                       "Split a sentence at a change of idea."),
    "sentence_spread": ("Variation in sentence length", "words", 2.5, "Rhythm",
                        "Try a short line after a longer explanation.",
                        "Smooth an abrupt jump between very short and long sentences."),
    "paragraph_words": ("Mean paragraph length", "words", 10.0, "Rhythm",
                        "Keep an example with the point it illustrates.",
                        "Give the next idea a paragraph of its own."),
    "short_sentences": ("Sentences of 6 words or fewer", "%", 12.0, "Rhythm",
                        "Let one key point stand on its own.",
                        "Link a string of short statements where the ideas belong together."),
    "long_sentences": ("Sentences of 25 words or more", "%", 8.0, "Rhythm",
                       "Allow a qualifying clause to stay with its claim.",
                       "Move a detour or example into its own sentence."),
    "tiny_lines": ("Lines of 1–3 words", "%", 12.0, "Layout",
                   "Consider isolating a brief refrain on its own line.",
                   "Rejoin a short line to the thought it completes."),
    "fragment_proxy": ("Short unpunctuated lines", "%", 10.0, "Layout",
                       "Try a brief heading where the thought changes.",
                       "Give a run of bare phrases a complete anchor sentence."),
    "single_sentence_paragraphs": ("One-sentence paragraphs", "%", 20.0, "Layout",
                                   "Consider giving the central sentence a paragraph break.",
                                   "Keep supporting sentences together."),
    "opening_question": ("Opens with a question", "%", 50.0, "Structure",
                         "Consider opening with the question the piece answers.",
                         "Try stating the main observation first."),
    "closing_question": ("Closes with a question", "%", 50.0, "Structure",
                         "If a response is wanted, end with one genuine question.",
                         "Consider ending with the final observation or decision."),
    "questions": ("Sentences ending in a question mark", "%", 10.0, "Structure",
                  "Frame a real uncertainty as a question.",
                  "Turn a rhetorical question into a statement."),
    "question_then_statement": ("Question followed by a non-question", "%", 10.0, "Structure",
                                "Try pairing a question with its answer.",
                                "Lead with an answer where a setup question feels redundant."),
    "repeated_openings": ("Adjacent sentences with the same first word", "%", 10.0, "Structure",
                          "Consider parallel phrasing for two related points.",
                          "Vary one repeated opening where it adds no emphasis."),
    "connective_openings": ("Sentences opening with a connective", "%", 8.0, "Structure",
                            "Mark a turn in the argument with a natural connective.",
                            "Drop an opening connector if the link is already clear."),
    "first_person": ("First-person singular", "%", 1.5, "Stance",
                     "If the brief supplies a personal view, give it directly.",
                     "Shift a self-reference to the subject where ownership stays clear."),
    "first_plural": ("First-person plural", "%", 1.5, "Stance",
                     "Name a shared action as ours only when the group is clear.",
                     "Check who is included in each use of ‘we’."),
    "second_person": ("Second-person address", "%", 1.5, "Stance",
                      "Speak directly to the reader where the advice applies.",
                      "Try describing a situation without assuming it applies to the reader."),
    "third_person": ("Third-person pronouns", "%", 1.5, "Stance",
                     "Use a pronoun for a repeated name if the referent is obvious.",
                     "Replace a vague pronoun with a specific subject."),
    "contractions": ("Contracted forms", "%", 1.3, "Diction",
                     "Read aloud and contract a phrase you would naturally shorten.",
                     "Spell out a contraction to give the statement more weight."),
    "articles": ("Articles", "%", 2.0, "Diction",
                 "Check if a clipped phrase needs an article for clarity.",
                 "Trim a noun-heavy phrase where a verb is clearer."),
    "conjunctions": ("Coordinating conjunctions", "%", 1.8, "Diction",
                     "Try joining related clauses with a simple connector.",
                     "Check whether a chain of clauses would read better as two sentences."),
    "prepositions": ("Common prepositions", "%", 2.5, "Diction",
                     "Clarify a relationship between stacked nouns.",
                     "Simplify a chain of prepositional phrases."),
    "modals": ("Modal verbs", "%", 1.2, "Stance",
               "Check whether a suggestion sounds more certain than the facts allow.",
               "Remove redundant hedging while keeping material qualifications."),
    "long_words": ("Words with 8 or more letters", "%", 5.0, "Diction",
                   "Keep a precise technical term when the reader knows it.",
                   "Replace an unnecessarily formal term with a familiar word."),
    "lexical_variety": ("Distinct words in a 20-word window", "%", 6.0, "Diction",
                        "Check whether a repeated phrase can be trimmed.",
                        "Use one consistent term for the same idea."),
    "exclamations": ("Sentences ending with an exclamation", "%", 8.0, "Punctuation",
                     "If the subject calls for emphasis, let one line carry it.",
                     "Reserve exclamation marks for the strongest point."),
    "comma_sentences": ("Sentences with commas", "%", 15.0, "Punctuation",
                        "Try adding a brief qualification where it aids clarity.",
                        "Give a comma-heavy sentence a simpler structure."),
    "dash_sentences": ("Sentences with a dash", "%", 8.0, "Punctuation",
                       "Consider a dash to signal an abrupt aside.",
                       "Try a full stop at a sharp turn."),
    "ellipsis_sentences": ("Sentences with an ellipsis", "%", 6.0, "Punctuation",
                           "Consider a pause if the thought genuinely trails off.",
                           "Close a finished thought with a period."),
    "parenthetical_sentences": ("Sentences with parentheses", "%", 8.0, "Punctuation",
                                "Consider putting a secondary detail in parentheses.",
                                "Promote a necessary aside into the main sentence."),
    "emoji_lines": ("Lines with emoji or pictographs", "%", 10.0, "Layout",
                    "Consider a familiar emoji only if it fits this audience.",
                    "Keep only the emoji that carry useful meaning."),
    "uppercase_words": ("All-caps words", "%", 2.0, "Layout",
                        "Check whether an established label has a standard capitalization.",
                        "Ease emphatic capitals while preserving names and acronyms."),
    "list_lines": ("Lines with list markers", "%", 12.0, "Layout",
                   "Consider a list for parallel items.",
                   "Fold a short list into prose when sequence is unimportant."),
}

_WORD = re.compile(r"[^\W_]+(?:['-][^\W_]+)*")
_LIST = re.compile(r"^\s*(?:[-+*•‣]|\d{1,4}[.)])\s+")
_EMOJI = re.compile("[\U0001f000-\U0001faff\u2600-\u27bf\ufe0f]")
_STOP = re.compile(r"""[.!?…]+["'”’)}\]]*""")
_ABBREV = re.compile(
    r"(?i:\b(?:mr|mrs|ms|dr|prof|sr|jr|st|fig|e\.g|i\.e))\.$|(?<!\w)[A-Z]\.$"
)
_DASH = re.compile(r"[–—]|\s-\s")
_CONNECTORS = frozenset(
    "and but or yet so then however therefore still instead because although meanwhile".split()
)
_FUNCTION = {
    "first_person": frozenset("i me my mine myself".split()),
    "first_plural": frozenset("we us our ours ourselves".split()),
    "second_person": frozenset("you your yours yourself yourselves".split()),
    "third_person": frozenset(
        "he him his himself she her hers herself it its itself they them their theirs themselves".split()
    ),
    "articles": frozenset("a an the".split()),
    "conjunctions": frozenset("and but or nor yet so".split()),
    "prepositions": frozenset(
        "at by for from in into of on to with about after before through between under over".split()
    ),
    "modals": frozenset("can could may might must shall should will would".split()),
}
_S_FORMS = frozenset("he she it that what who when where why how there here let".split())


def _normalize(text: str) -> str:
    if not isinstance(text, str):
        raise TypeError("Expected writing as a string.")
    return unicodedata.normalize("NFC", text).replace("’", "'").replace("‘", "'")


def tokens(text: str) -> list[str]:
    """Return case-folded words and numbers with internal hyphens and apostrophes."""
    return _WORD.findall(_normalize(text).casefold())


def _line_sentences(line: str) -> list[str]:
    start = 0
    parts = []
    for match in _STOP.finditer(line):
        end = match.end()
        if end < len(line):
            if not line[end].isspace() and not _EMOJI.match(line, end):
                continue
            if match[0] == "." and _ABBREV.search(line[max(0, end - 12):end]):
                continue
        part = line[start:end].strip()
        if _WORD.search(part):
            parts.append(part)
        start = end
    if _WORD.search(line, start):
        parts.append(line[start:].strip())
    return parts


def sentences(text: str) -> list[str]:
    """Preserve wording and treat hard line breaks as additional boundaries."""
    if not isinstance(text, str):
        raise TypeError("Expected writing as a string.")
    return [part for line in text.splitlines() for part in _line_sentences(_LIST.sub("", line))]


def _percent(numerator: int, denominator: int) -> float:
    return 100.0 * numerator / denominator if denominator else 0.0


def _moving_variety(words: list[str], width: int = 20) -> float:
    """Average the share of unique tokens in each full window, in linear time."""
    size = min(width, len(words))
    if not size:
        return 0.0
    counts = Counter(words[:size])
    total = len(counts)
    for index in range(size, len(words)):
        old = words[index - size]
        counts[old] -= 1
        if not counts[old]:
            del counts[old]
        counts[words[index]] += 1
        total += len(counts)
    return _percent(total, (len(words) - size + 1) * size)


def _contraction(word: str) -> bool:
    return word.endswith(("n't", "'m", "'re", "'ve", "'ll", "'d")) or (
        word.endswith("'s") and word[:-2] in _S_FORMS
    )


def _base_word(word: str) -> str:
    if word.endswith("n't"):
        stem = word[:-3]
        return {"ca": "can", "wo": "will", "sha": "shall"}.get(stem, stem)
    return word.partition("'")[0] if _contraction(word) else word


def _language(raw: list[str]) -> dict[str, float]:
    words = [w.casefold() for w in raw]
    counts = Counter(map(_base_word, words))
    n = len(words)
    return {
        **{key: _percent(sum(counts[w] for w in lexicon), n)
           for key, lexicon in _FUNCTION.items()},
        "contractions": _percent(sum(map(_contraction, words)), n),
        "uppercase_words": _percent(sum(w.isupper() and len(w) > 1 for w in raw), n),
        "long_words": _percent(sum(sum(map(str.isalpha, w)) >= 8 for w in raw), n),
        "lexical_variety": _moving_variety(words),
    }


def _rhythm(groups: list[list[str]], lengths: list[int]) -> dict[str, float]:
    return {
        "sentence_words": fmean(lengths) if lengths else 0.0,
        "sentence_spread": float(pstdev(lengths)) if lengths else 0.0,
        "paragraph_words": float(sum(lengths)) / len(groups) if groups else 0.0,
        "short_sentences": _percent(sum(n <= 6 for n in lengths), len(lengths)),
        "long_sentences": _percent(sum(n >= 25 for n in lengths), len(lengths)),
        "single_sentence_paragraphs": _percent(sum(len(g) == 1 for g in groups), len(groups)),
    }


def _layout(lines: list[str]) -> dict[str, float]:
    clean = [_LIST.sub("", line) for line in lines]
    sizes = [len(_WORD.findall(line)) for line in clean]
    fragments = sum(
        1 <= n <= 6 and not _STOP.search(line) for line, n in zip(clean, sizes)
    )
    return {
        "tiny_lines": _percent(sum(1 <= n <= 3 for n in sizes), len(lines)),
        "fragment_proxy": _percent(fragments, len(lines)),
        "emoji_lines": _percent(sum(bool(_EMOJI.search(line)) for line in lines), len(lines)),
        "list_lines": _percent(sum(bool(_LIST.match(line)) for line in lines), len(lines)),
    }


def _structure(parts: list[str], first: list[str]) -> dict[str, float]:
    n = len(parts)
    ends = [part.rstrip("\"'”’)}]") for part in parts]
    tails = [s[len(s.rstrip(".?!…")):] for s in ends]
    questions = ["?" in tail for tail in tails]
    return {
        "opening_question": 100.0 if questions and questions[0] else 0.0,
        "closing_question": 100.0 if questions and questions[-1] else 0.0,
        "questions": _percent(sum(questions), n),
        "exclamations": _percent(sum("!" in tail for tail in tails), n),
        "question_then_statement": _percent(
            sum(a and not b for a, b in zip(questions, questions[1:])), max(0, n - 1)
        ),
        "repeated_openings": _percent(sum(a == b for a, b in zip(first, first[1:])), max(0, n - 1)),
        "connective_openings": _percent(sum(w in _CONNECTORS for w in first), n),
        "comma_sentences": _percent(sum("," in p for p in parts), n),
        "dash_sentences": _percent(sum(bool(_DASH.search(p)) for p in parts), n),
        "ellipsis_sentences": _percent(sum("..." in p or "…" in p for p in parts), n),
        "parenthetical_sentences": _percent(sum("(" in p and ")" in p for p in parts), n),
    }


def measure(text: str) -> dict[str, float]:
    """Return only numeric properties, with each percentage scaled to 0–100."""
    source = _normalize(text).replace("\r\n", "\n").replace("\r", "\n")
    lines = [line.strip() for line in source.splitlines() if line.strip()]
    groups = [sentences(p) for p in re.split(r"\n[^\S\n]*\n", source)]
    groups = [group for group in groups if group]
    parts = [part for group in groups for part in group]
    samples = [_WORD.findall(part) for part in parts]
    return {
        **_rhythm(groups, [len(s) for s in samples]),
        **_layout(lines),
        **_structure(parts, [s[0].casefold() for s in samples]),
        **_language([w for s in samples for w in s]),
    }
