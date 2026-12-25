"""Compare two local drafts. Only review.txt belongs in the reviewer's hands."""

import argparse
from datetime import datetime, timezone
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import secrets
import sys

_MAX = 1024 * 1024
_INVALID = re.compile(r"[\x00-\x08\x0b-\x0c\x0e-\x1f\x7f-\x9f\ud800-\udfff\u202a-\u202e\u2066-\u2069]")
_LABELS = ("previous", "revised")
_MISMATCH = "The review or its key has changed. Do not use this trial."


def _path(path):
    if not isinstance(path, Path) or ".." in path.parts or not str(path).isprintable():
        raise ValueError("Choose a local path without parent traversal.")
    full = path.absolute()
    if sys.platform == "darwin" and full.parts[1:2] in (("tmp",), ("var",)):
        full = Path("/private").joinpath(*full.parts[1:])
    if any(p.is_symlink() for p in (full, *full.parents)):
        raise ValueError("Use local files and folders without symbolic links.")
    return full


def _read(path, limit):
    try:
        src = _path(path)
        if not src.is_file():
            raise ValueError("Choose a regular file.")
        flags = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_NONBLOCK", 0)
        with os.fdopen(os.open(src, flags), "rb") as reader:
            data = reader.read(limit + 1)
        if len(data) > limit:
            raise ValueError("A trial file is too large. Limit each draft to 1 MiB.")
        return data
    except OSError:
        raise ValueError("Cannot read the trial files.") from None


def _draft(path):
    try:
        text = _read(path, _MAX).decode("utf-8-sig")
    except UnicodeError:
        raise ValueError("Supply plain UTF-8 text.") from None
    if not text.strip() or _INVALID.search(text):
        raise ValueError("Choose nonempty drafts without control characters.")
    if any(line.strip().lower() in {"=== a ===", "=== b ==="} for line in text.splitlines()):
        raise ValueError("Remove review labels from the source drafts.")
    return text.replace("\r\n", "\n").replace("\r", "\n")


def _json(record):
    return (json.dumps(record, ensure_ascii=False, sort_keys=True) + "\n").encode()


def _new(path, raw):
    try:
        flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL
        with os.fdopen(os.open(path, flags, 0o600), "wb") as stream:
            stream.write(raw)
            stream.flush()
            os.fsync(stream.fileno())
    except FileExistsError:
        raise ValueError("This trial already has a record. A second vote is not allowed.") from None
    except OSError:
        raise ValueError("Could not save the trial. Inspect its files before retrying.") from None


def _header(first, nonce, body):
    seal = sha256(f"voiceid.blind.v1:{first}:{nonce}:".encode() + body).hexdigest()
    return f"Draft comparison   {seal}\n"


def prepare(previous: Path, revised: Path, out: Path) -> Path:
    """Create one new packet and privately bind both the order and review bytes."""
    trial = _path(out)
    drafts = (_draft(previous), _draft(revised))
    if drafts[0].strip() == drafts[1].strip():
        raise ValueError("Choose two different drafts from the same brief.")
    first, nonce = secrets.randbelow(2), secrets.token_hex(32)
    body = ("Check both drafts against the same brief. Which would you use with less editing?\n"
              "Choose A, B or tie. Give one reason without changing this file.\n\n"
              f"=== A ===\n\n{drafts[first]}\n\n=== B ===\n\n{drafts[1-first]}\n").encode()
    packet = _header(first, nonce, body).encode() + body
    key = {"first": first, "nonce": nonce, "digest": sha256(packet).hexdigest()}
    try:
        trial.mkdir(mode=0o700, parents=True, exist_ok=False)
    except OSError:
        raise ValueError("Choose a fresh, writable trial folder.") from None
    _new(trial / ".key.json", _json(key))
    _new(trial / "review.txt", packet)
    return trial / "review.txt"


def _verify(trial):
    raw = _read(trial / ".key.json", 1024)
    packet = _read(trial / "review.txt", 2 * _MAX + 1024)
    try:
        key = json.loads(raw)
    except (ValueError, RecursionError):
        raise ValueError(_MISMATCH) from None
    if not isinstance(key, dict) or set(key) != {"first", "nonce", "digest"}:
        raise ValueError(_MISMATCH)
    first, nonce = key["first"], key["nonce"]
    if (type(first) is not int or first not in (0, 1) or not isinstance(nonce, str)
            or not re.fullmatch("[0-9a-f]{64}", nonce)
            or key["digest"] != sha256(packet).hexdigest()
            or not packet.startswith(_header(first, nonce, packet.partition(b"\n")[2]).encode()) or raw != _json(key)):
        raise ValueError(_MISMATCH)
    return first, key["digest"]


def choose(trial: Path, pick: str, reason: str) -> dict:
    """Persist one explicit decision exclusively before disclosing the mapping."""
    trial = _path(trial)
    if not isinstance(pick, str) or pick.strip().lower() not in {"a", "b", "tie"}:
        raise ValueError("Choose A, B or tie.")
    if (not isinstance(reason, str) or not reason.strip() or len(reason) > 2000
            or _INVALID.search(reason)):
        raise ValueError("Give a brief reason of up to 2,000 characters.")
    vote = pick.strip().upper() if len(pick.strip()) == 1 else "tie"
    first, digest = _verify(trial)
    mapping = {"A": _LABELS[first], "B": _LABELS[1-first]}
    record = {"pick": vote, "preferred": mapping.get(vote, "tie"), "reason": reason.strip(),
              "order": mapping, "review_sha256": digest,
              "recorded_utc": datetime.now(timezone.utc).isoformat()}
    _new(trial / "decision.json", _json(record))
    return record


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    actions = parser.add_subparsers(dest="action", required=True)
    setup = actions.add_parser("prepare", help="Create one anonymous review packet.")
    for field in ("previous", "revised", "out"):
        setup.add_argument("--" + field, type=Path, required=True)
    vote = actions.add_parser("choose", help="Record the writer's choice once and reveal the order.")
    vote.add_argument("trial", type=Path)
    vote.add_argument("--pick", required=True, metavar="A|B|tie")
    vote.add_argument("--reason", required=True)
    args = parser.parse_args(argv)
    try:
        if args.action == "prepare":
            prepare(args.previous, args.revised, args.out)
            print("Review only review.txt inside the trial folder. Keep the other files private.")
        else:
            record = choose(args.trial, args.pick, args.reason)
            print(f"Saved decision.json. Preference: {record['preferred']}. "
                  f"A: {record['order']['A']}. B: {record['order']['B']}.")
    except (OSError, ValueError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
