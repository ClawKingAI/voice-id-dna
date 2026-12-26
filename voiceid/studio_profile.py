"""One private sample collection per audience, using the CLI's profile schema."""

from collections import Counter
from pathlib import Path
from uuid import uuid4

from . import ingest, metrics, profile, weekly

_MAX_SAMPLE = 256 * 1024
_MAX_COLLECTION = 4 * 1024 * 1024
_SIGNALS = {
    "sentence_words": ("Sentence length", "Average number of words in a sentence."),
    "paragraph_words": ("Paragraph length", "Average number of words in a paragraph."),
    "short_sentences": ("Short sentences", "Share of sentences with six words or fewer."),
    "questions": ("Questions", "Share of sentences that end in a question mark."),
    "contractions": ("Contractions", "Share of words written as contractions."),
    "second_person": ("Direct address", "Share of words that address the reader as you."),
}


def save(folder: Path, rows: list[dict]):
    # Ingestion assigns positional IDs. Use a separate identity for destructive actions.
    records = ({**row, "studioId": row.get("studioId") or uuid4().hex} for row in rows)
    data = b"".join(weekly._encoded(row) + b"\n" for row in records)
    if len(data) > _MAX_COLLECTION:
        raise ValueError("Keep each audience’s writing collection within 4 MiB.")
    folder.mkdir(mode=0o700, exist_ok=True)
    with weekly._stage(folder / "samples.jsonl", data):
        pass


def read(folder: Path) -> list[dict]:
    path = folder / "samples.jsonl"
    weekly._regular(path)
    if not path.exists():
        return []
    rows, _ = ingest.load(path)
    if any(r["register"] != folder.name for r in rows):
        raise ValueError("This sample collection belongs to a different audience.")
    # The CLI intentionally discards Studio metadata. Preserve it on the local side only.
    saved = [item for _, item in ingest._records(ingest._read(path, _MAX_COLLECTION), ".jsonl")]
    if len(saved) != len(rows):
        raise ValueError("Review the sample collection before making changes.")
    return [{**row, "studioId": item.get("studioId") or weekly._digest(row)}
            for row, item in zip(rows, saved)]


def _sample_id(row: dict) -> str:
    # A manual change to the selected text also invalidates old confirmation screens.
    return weekly._digest([row["studioId"], row["register"], row["text"]])


def remove(folder: Path, sample_id: str):
    """Remove one visible sample under the caller's workspace lock."""
    rows = read(folder)
    matches = [row for row in _training(rows) if _sample_id(row) == sample_id]
    if len(matches) != 1:
        raise ValueError("This sample changed or was removed. Reopen the profile and select it again.")
    save(folder, [row for row in rows if row is not matches[0]])


def _sample(text: str, register: str) -> dict:
    if (not isinstance(text, str) or ingest.CONTROL.search(text)
            or len(text.encode("utf-8")) > _MAX_SAMPLE):
        raise ValueError("Choose plain text up to 256 KiB per sample.")
    parsed = ingest._parse({"text": text}, register, None, "", Counter())
    if not parsed or not metrics.tokens(parsed[1]["text"]):
        raise ValueError("Each sample needs at least one readable word outside quoted lines.")
    return parsed[1]


def append(folder: Path, samples: list[str]):
    if not isinstance(samples, list) or not 1 <= len(samples) <= 100:
        raise ValueError("Import between 1 and 100 samples at a time.")
    existing = read(folder)
    batch = [_sample(text, folder.name) for text in samples]
    if len(existing) + len(batch) > ingest.MAX_ROWS:
        raise ValueError("Too many samples in this audience.")
    train, reserved, _ = profile.split([*existing, *batch])
    if len(train) + len(reserved) <= len(existing):
        raise ValueError("These samples duplicate existing writing or held-out passages.")
    save(folder, [*train, *reserved])


def _training(rows: list[dict]) -> list[dict]:
    return [row for row in rows if row["role"] == "train"]


def counts(rows: list[dict]) -> dict:
    sizes = [len(metrics.tokens(row["text"])) for row in _training(rows)]
    return {"count": len(sizes), "words": sum(sizes), "sampleWords": sizes}


def describe(rows: list[dict], register: str) -> dict:
    visible = _training(rows)
    samples = [row["text"] for row in visible]
    if not samples:
        return dict(count=0, words=0, signals=[], samples=[], sampleIds=[], sampleWords=[],
                    guide="", portable=None, strength="empty")
    portable, _ = profile.build(rows, {})
    stats = portable["registers"][register]
    signals = [{"label": label, "value": round(stats["stats"][key][1], 1),
                "unit": metrics.CATALOG[key][1], "description": description}
               for key, (label, description) in _SIGNALS.items()]
    return dict(count=stats["documents"], words=stats["words"], signals=signals,
                samples=samples, sampleIds=[_sample_id(row) for row in visible],
                sampleWords=[len(metrics.tokens(s)) for s in samples],
                strength=stats["strength"], guide=profile.summary(portable, register),
                portable=portable)
