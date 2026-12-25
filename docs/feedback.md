# Learn from the edits you actually make

Save a draft and the owner's final revision together. Three messages from the fictional studio demonstrate why this helps. The owner cuts “We're excited to announce” from all three customer emails. Twice, the owner changes “at your earliest convenience” to “when you can.” The system proposes both edits and waits for an explicit choice on each one.

## Try it

From the project root, after building the example profile in `private/studio`, run

```sh
python3 -m voiceid learn examples/edits.jsonl --register customer --out private/review.json
cp -n private/review.json private/approved.json
```

Review each suggestion in `private/approved.json`. Use `evidence_lines` to find the original pairs in the edits file. If you want the first change, switch just that rule's `"approved": false` to `"approved": true`. Leave its wording and evidence intact. An empty replacement means remove the phrase. Save, then check the draft.

```sh
python3 -m voiceid check private/studio examples/draft.txt --register customer --policy private/approved.json
```

The approved opening should be flagged at its location. No draft is rewritten. Turn the setting back to `false` to retire the rule. A fresh learning run starts with every rule disabled. Use a new review filename for new runs so you can compare changes.

## Bring your own revisions

Use a separate UTF-8 JSONL file per writer. Each nonblank line needs exactly three fields.

```json
{"register":"customer","before":"Collect them at your earliest convenience.","after":"Collect them when you can."}
```

Include only authorized revisions. Keep the pairs, proposed rules, approved policies and any prompts that use them private. Even a short phrase could identify a client. Keep all of these files out of the training folder and away from withheld evaluation samples.

- Use a lowercase register label starting with a letter, up to 40 letters, digits, underscores or hyphens. A policy applies only to its register.
- Each side needs nonblank text and at most 1,500 tokens, including punctuation. Split long chapters into corresponding sections. Each file can contain up to 10,000 pairs and 4 MiB.
- Capitalization, spacing and straight versus curly apostrophes are ignored in comparisons. Other punctuation matters. Exact duplicate token pairs are counted once. Review related drafts yourself so minor variants of one revision do not dominate.
- A sequence comparison finds short replacements and deletions repeated in at least two distinct pairs. It skips insertions, punctuation-only edits and spans over 12 tokens or 120 characters. Multiple occurrences in one pair supply one vote. The counts show changed pairs used, duplicate pairs, unchanged pairs and rows from other registers.
- Check for accidental changes to names, dates, facts or promises before approving. Repetition alone cannot establish the owner's intent. Where alternatives conflict, approve at most one replacement for a given phrase. The checker reports literal matches with one-based line and column positions, even inside quotations. Preserve quotations and meaning when considering suggestions. Split very long drafts if there are over 10,000 matches.
