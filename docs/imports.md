# Choosing writing samples

Start with one writer. Separate writing by purpose, especially when the same person writes social posts, long chapters, internal memos and customer email. Keep permission, drafts, source files and generated reports outside the repository. Use a dedicated local folder. A folder scan reads every supported file under it.

## A folder of writing

Save each piece as a separate UTF-8 `.txt` or `.md` file, or a simple `.docx` document.

```text
samples/
  social/
    field-note.txt
    launch.md
  internal/
    decision.docx
    meeting-notes.txt
```

The first folder below the selected root sets the register. A file directly under the root uses the chosen default register, initially `general`. Use lowercase names beginning with a letter, up to 40 characters of English letters, digits, hyphens and underscores. A register on a structured record takes priority. Different roles at the same organization may need entirely separate profiles.

One Word document counts as one sample. The reader joins body paragraphs, including table text. It ignores headers, footers, notes and comments. Resolve tracked changes first. For text boxes, complex layouts or a document with other voices, save reviewed passages separately as plain text. The importer does not follow links or extract attached files.

## A collection with source labels

For books, interview excerpts and posts, prefer one record per independent piece in a UTF-8 JSON array, JSON Lines file or CSV with unique lowercase headers. A single JSON object also works. Keep quotation marks, punctuation and paragraph breaks faithful. Escape embedded newlines as `\n` in JSON.

```json
[
  {"author":"River","register":"memo","text":"The printer is back upstairs. Please print one test label before the morning shift.","date":"2026-02-01"},
  {"author":"River","register":"memo","text":"We moved the handoff to Thursday. Send your notes by noon.","group":"handoff","role":"holdout"},
  {"author":"River","register":"memo","text":"Copy supplied by the agency.","provenance":"edited"}
]
```

| Field | Meaning |
| --- | --- |
| `text` | Required writing. Empty samples are counted and skipped. |
| `register` | A context such as `newsletter`, `customer-email` or `chapter`. |
| `author` | Writer label. Use `--author River` to include only matching rows, ignoring case. Unlabeled rows are skipped when selecting an author. Without a selector, mixing author labels, even labeled and unlabeled rows, stops the import. |
| `provenance` | Only `original` enters the profile. Blank or missing values assume the writer supplied original work. Label other material explicitly, for example `ai`, `edited`, `quote` or `reference`. |
| `role` | Use `train` for eligible examples and `holdout` to reserve material for checking. Default is `train`. |
| `group` | The same label for related excerpts, reposts and versions of a work. |
| `date` | Optional calendar date in `YYYY-MM-DD` format. |

Use the exact field names. Extra columns are ignored. A field called `source`, `is_edited` or `byline` will not set provenance or authorship. The importer trusts these labels and cannot establish who wrote the text. Keep reference material outside the sample folder unless explicitly labeled. Remove inline quotations, boilerplate, copied emails, signatures, code, Markdown front matter and transcript artifacts before import. Lines beginning with `>` after indentation are filtered automatically.

## Facebook post exports

Point to an individual JSON posts file from a downloaded archive. Do not point at an entire account export. The supported shape is a list of post objects, a single post object or an object with one `posts` list.

```json
[{"timestamp": 1735689600, "data": [{"post": "I opened the studio early. Nobody came until nine."}]}]
```

The reader uses only direct `data[].post` strings and a UTC date from an optional Unix timestamp in seconds. It joins multiple text segments from one post. It skips metadata-only entries, marked reshares and common English share titles. Attachments, comments, captions inside media, private messages and user tags are outside this format. The reader attempts to repair UTF-8 text represented as Latin-1 bytes. Review unusual characters and remove third-party writing, especially when the export is localized. No profile owner is inferred from titles. For an unlabeled export, select the correct file and set the register to `social`. Do not use an author selector on unlabeled posts.

## Interview turns

With `--speaker River`, the following input keeps both of River's replies in one document.

```text
[00:03] Host: How did you decide?
[00:06] River: I took the long way home.
River: We saw the empty building on the corner.
```

Use one labeled turn per line, with an optional timestamp in `MM:SS` or `HH:MM:SS` format. Fractional seconds and square brackets are accepted. Labels match literally, ignoring case, and require a colon. Unlabeled continuations are skipped. Join those to the labeled line in advance. The speaker filter applies to every selected file. Keep transcripts in a dedicated collection so this filter does not remove unrelated prose.

## Audit the import

Each accepted piece gets an opaque ID for the current run. The private locator uses a percent-encoded relative file path. A suffix such as `#3` identifies the third physical line of JSONL, the third JSON object in an array or the third logical CSV row counting the header. The pointer can reveal a name. Keep it private.

Exclusions count records for `provenance`, `author`, `reshare`, `metadata` and `empty`. The `blockquote_lines` and `speaker_lines` counts refer to removed lines. The `hidden` and `unsupported` counts refer to skipped directory entries. These counts use different units and cannot be summed to calculate rejected documents. Hidden entries and Word lock files are skipped when scanning a folder. A symlink encountered in selected material stops the import.

Limits are 32 MiB per file, 64 MiB per collection, 100,000 input records, 12 levels below the chosen root and 1 million characters per piece. For Word files the larger of the file size and the uncompressed main XML size counts toward the collection limit. CSV also inherits the Python CSV field size limit. Use JSONL for large sections, keep related sections in one group and check the import counts before relying on a profile.
