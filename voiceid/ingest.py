"""Bounded, offline loading of a curated, single-writer corpus."""
from __future__ import annotations

import csv
import io
import json
import re
import unicodedata
from collections import Counter
from datetime import date, datetime, timezone
from pathlib import Path
from urllib.parse import quote
from xml.etree import ElementTree
from zipfile import BadZipFile, ZipFile
from zlib import error as ZlibError

MAX_FILE = 32 * 1024 * 1024
MAX_TOTAL = 64 * 1024 * 1024
MAX_TEXT = 1_000_000
MAX_ROWS = 100_000
FORMATS = {'.txt', '.md', '.json', '.jsonl', '.csv', '.docx'}
REGISTER = re.compile('[a-z][a-z0-9_-]{0,39}')
CONTROL = re.compile(r'[\x00-\x08\x0b\x0c\x0e-\x1f\x7f\ud800-\udfff]')
TIME = r'(?:\[?(?:\d{1,3}:)?\d\d:\d\d(?:[.,]\d+)?\]?\s*)?'
WORD = '{http://schemas.openxmlformats.org/wordprocessingml/2006/main}'


def _sources(root, counts, level=0):
    if level > 12:
        raise ValueError('Too many nested folders.')
    if root.is_symlink():
        raise ValueError('Use original files and folders without symlinks.')
    if root.is_dir():
        for child in sorted(root.iterdir()):
            if child.name.startswith(('.', '~$')):
                counts['hidden'] += 1
            else:
                yield from _sources(child, counts, level + 1)
    elif not root.is_file():
        raise ValueError('Select an existing file or folder.')
    elif root.suffix.lower() in FORMATS:
        yield root
    elif level:
        counts['unsupported'] += 1
    else:
        raise ValueError('Supported inputs are TXT, MD, CSV, JSON, JSONL and DOCX.')


def _docx(raw, budget):
    """Read the body only. Never unpack archives to disk or load external resources."""
    try:
        with ZipFile(io.BytesIO(raw)) as package:
            if package.namelist().count('word/document.xml') != 1:
                raise ValueError('Expected one Word document body.')
            with package.open('word/document.xml') as stream:
                xml = stream.read(min(budget, MAX_FILE) + 1)
        if len(xml) > min(budget, MAX_FILE) or b'\0' in xml or b'<!DOCTYPE' in xml:
            raise ValueError('Unsafe or oversized Word document body.')
        body = ElementTree.fromstring(xml).find(WORD + 'body')
        if body is None:
            raise ValueError('Expected a Word document body.')
        review = {WORD + name for name in ('del', 'ins', 'moveFrom', 'moveTo', 'txbxContent', 'altChunk')}
        if any(e.tag in review for e in body.iter()):
            raise ValueError('Please review changes and text boxes, then save as plain text.')
        breaks = {WORD + 'br': '\n', WORD + 'cr': '\n', WORD + 'tab': '\t'}
        paragraphs = []
        for p in body.iter(WORD + 'p'):
            parts = [e.text or '' if e.tag == WORD + 't' else breaks.get(e.tag, '')
                     for e in p.iter()]
            paragraphs.append(''.join(parts))
        return '\n\n'.join(paragraphs), len(xml)
    except (BadZipFile, RuntimeError, KeyError, ElementTree.ParseError, ZlibError,
            NotImplementedError, EOFError, LookupError) as exc:
        raise ValueError('Cannot read this DOCX. Export the text as UTF-8.') from exc


def _repair_facebook(text):
    # Some exports serialize UTF-8 octets as ISO-8859-1 code points.
    try:
        return text.encode('latin1').decode('utf-8')
    except UnicodeError:
        return text


def _facebook(item, counts):
    title = _field(item, 'title')
    if (item.get('shared_post') or item.get('reshared') or
            re.search(r"\bshared\b.*\b(?:link|post|photo|video|memory|story|reel)\b",
                      title, re.IGNORECASE)):
        counts['reshare'] += 1
        return None
    parts = item.get('data', [])
    if not isinstance(parts, list) or any(not isinstance(p, dict) for p in parts):
        raise ValueError('Malformed Facebook data.')
    body = '\n'.join(_repair_facebook(_field(p, 'post')) for p in parts if 'post' in p)
    if not body.strip():
        counts['metadata'] += 1
        return None
    day = ''
    if 'timestamp' in item:
        stamp = item['timestamp']
        if type(stamp) is not int:
            raise ValueError('Expected Unix seconds for a Facebook timestamp.')
        try:
            day = datetime.fromtimestamp(stamp, timezone.utc).date().isoformat()
        except (OverflowError, ValueError, OSError) as exc:
            raise ValueError('Invalid Facebook timestamp.') from exc
    return {**item, 'text': body, 'date': day}


def _unique(pairs):
    result = dict(pairs)
    if len(result) != len(pairs):
        raise ValueError('Repeated JSON keys.')
    return result


def _reject_constant(_):
    raise ValueError('Invalid JSON constant.')


def _decode_json(text):
    return json.loads(text, object_pairs_hook=_unique, parse_constant=_reject_constant)


def _records(raw, ext):
    text = raw.decode('utf-8-sig').replace('\r\n', '\n').replace('\r', '\n')
    if ext in ('.txt', '.md'):
        yield 0, {'text': text}
    elif ext == '.csv':
        table = csv.DictReader(io.StringIO(text), strict=True)
        headers = table.fieldnames or []
        if 'text' not in headers or len(headers) != len(set(headers)):
            raise ValueError('CSV requires a text column and unique headers.')
        for index, row in enumerate(table, 2):
            if None in row or None in row.values():
                raise ValueError('CSV row needs one value per column.')
            yield index, row
    elif ext == '.jsonl':
        for index, line in enumerate(io.StringIO(text), 1):
            if line.strip():
                yield index, _decode_json(line)
    else:
        data = _decode_json(text)
        if isinstance(data, dict):
            if 'posts' in data and len(data) != 1:
                raise ValueError('Put metadata on individual records within posts.')
            data = data.get('posts', [data])
        if not isinstance(data, list):
            raise ValueError('Expected a JSON object or list of objects.')
        yield from enumerate(data, 1)


def _field(row, name, default=''):
    value = row.get(name, '')
    if not isinstance(value, str) or CONTROL.search(value):
        raise ValueError(f'Expected valid text for {name}.')
    if name != 'text' and name != 'post' and len(value) > 1024:
        raise ValueError(f'{name} is too long.')
    return value.strip() or default


def _clean(text, matcher, counts):
    lines = []
    for line in text.splitlines():
        if matcher and line.strip():
            match = matcher.match(line)
            if not match:
                counts['speaker_lines'] += 1
                continue
            line = line[match.end():]
        if line.lstrip().startswith('>'):
            counts['blockquote_lines'] += 1
            continue
        lines.append(line)
    return unicodedata.normalize('NFC', '\n'.join(lines).strip())


def _validate(register, role, day):
    if not REGISTER.fullmatch(register):
        raise ValueError('Use a register like social or client-email (1–40 lowercase characters).')
    if role not in ('train', 'holdout'):
        raise ValueError('Role must be train or holdout.')
    if day:
        try:
            valid = date.fromisoformat(day).isoformat() == day
        except ValueError:
            valid = False
        if not valid:
            raise ValueError('Use a valid YYYY-MM-DD date.')


def _parse(row, register, matcher, author, counts):
    if not isinstance(row, dict):
        raise ValueError('Each record must be an object.')
    if _field(row, 'provenance', 'original').casefold() != 'original':
        counts['provenance'] += 1
        return None
    writer = _field(row, 'author').casefold()
    if author and writer != author:
        counts['author'] += 1
        return None
    if 'text' not in row:
        if not {'data', 'attachments', 'timestamp'}.intersection(row):
            raise ValueError('A record is missing its text field.')
        row = _facebook(row, counts)
        if row is None:
            return None
    text = _field(row, 'text')
    if len(text) > MAX_TEXT:
        raise ValueError('Split long documents into sections of at most one million characters.')
    text = _clean(text, matcher, counts)
    if not text:
        counts['empty'] += 1
        return None
    selected = _field(row, 'register', register)
    role = _field(row, 'role', 'train')
    day = _field(row, 'date')
    _validate(selected, role, day)
    return writer, dict(text=text, register=selected, role=role, date=day, group=_field(row, 'group'))


def _read(path, budget):
    if path.stat().st_size > min(MAX_FILE, budget):
        raise ValueError('Input exceeds the file or collection size limit.')
    with path.open('rb') as f:
        data = f.read(min(MAX_FILE, budget) + 1)
    if len(data) > min(MAX_FILE, budget):
        raise ValueError('Input exceeds the file or collection size limit.')
    return data


def _file_records(source, remaining):
    raw = _read(source, remaining)
    ext = source.suffix.lower()
    if ext == '.docx':
        body, expanded = _docx(raw, remaining)
        return [(0, {'text': body})], max(expanded, len(raw))
    return _records(raw, ext), len(raw)


def load(path: Path, *, register: str = 'general', author: str = '',
         speaker: str = '') -> tuple[list[dict], dict[str, int]]:
    """Return accepted documents and counts of omitted rows, files and lines."""
    _validate(register, 'train', '')
    path = Path(path)
    if any(label and not label.strip() for label in (author, speaker)):
        raise ValueError('Use a nonblank speaker or author label.')
    writer = author.strip().casefold()
    matcher = (re.compile(r'^\s*' + TIME + re.escape(speaker.strip()) + r'\s*:\s*', re.I)
               if speaker.strip() else None)
    counts, authors, accepted = Counter(), set(), []
    remaining, records = MAX_TOTAL, 0
    try:
        for source in _sources(path, counts):
            relative = source.relative_to(path) if path != source else Path(path.name)
            context = relative.parts[0] if len(relative.parts) > 1 else register
            locator = quote(relative.as_posix())
            rows, size = _file_records(source, remaining)
            remaining -= size
            for number, row in rows:
                records += 1
                if records > MAX_ROWS:
                    raise ValueError('Too many input records.')
                parsed = _parse(row, context, matcher, writer, counts)
                if not parsed:
                    continue
                owner, sample = parsed
                authors.add(owner)
                if len(authors) > 1:
                    raise ValueError('Multiple author labels found. Use --author or curate one writer per run.')
                pointer = f'{locator}#{number}' if number else locator
                accepted.append(dict(id=f's{len(accepted) + 1:05d}', locator=pointer, **sample))
    except (OSError, UnicodeError, csv.Error, json.JSONDecodeError, RecursionError) as exc:
        raise ValueError('Cannot read source. Check permission, UTF-8 and file structure.') from exc
    return accepted, dict(counts)
