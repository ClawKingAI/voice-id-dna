# The writer has the last word

An editor cuts “We're excited to announce” from three customer emails. By the next review, Voice ID DNA can show the drafts, the cuts and any final messages where the writer deliberately kept those words. The editor decides whether the next draft should flag that opening.

One private folder holds one writer's corrections for one context. A customer email rule stays out of board memos and essays. Each review starts from the last approved policy and the full correction history. The next draft check uses the approved changes. The writer's next revision supplies new evidence.

## Try a review with fictional edits

Start from the repository root using a fresh demo folder. These shell commands create a new profile and review folder for the fictional studio.

```sh
mkdir -p private
python3 -m voiceid build examples/studio.jsonl --out private/demo-studio
mkdir -m 700 private/demo-desk && cp examples/edits.jsonl private/demo-desk/edits.jsonl
python3 -m voiceid weekly private/demo-desk --register customer
```

The fixture has three distinct customer corrections, one duplicate and one edit for a different audience. Two preferences qualify for review.

| Proposed change | Supporting rows | Final messages it would flag |
| --- | --- | --- |
| Remove “We're excited to announce” | 1, 2, 3 | None |
| Prefer “when you can” to “at your earliest convenience” | 1, 2 | None |

Choose either the interactive desk or the command below to review this proposal. Check whether a repeated substitution changes a promise, a quotation or the date someone needs to act.

### Interactive review

```sh
python3 -m voiceid desk private/demo-desk --register customer
```

Choose `2` to see short before-and-after excerpts from the recorded edits. The desk also shows examples of conflicts with final wording. Choose `A` to approve, `R` to reject or `D` to defer each change. Type `APPLY` to confirm the approvals and rejections, or press Enter to cancel the review. Deferring every change leaves the revision unchanged.

A deferred change remains eligible for the next review without new edits. If you approve a competing replacement for the same phrase, the deferred alternative stays hidden while that preference is active. Undoing the approval makes the alternative eligible again.

### Command-line review

The direct `review` command requires an explicit accept or reject for every rule. In this example, the owner wants the shorter opening and prefers to keep scheduling language flexible.

Replace `CANDIDATE_ID` with the long ID from the report you just reviewed. Confirm the two shorter rule IDs agree with that report. Only use this example decision with the fictional fixture.

```sh
python3 -m voiceid review private/demo-desk CANDIDATE_ID --accept 41f71d87e85e1c25 --reject ae517629b1486603
python3 -m voiceid check private/demo-studio examples/draft.txt --register customer --home private/demo-desk
python3 -m voiceid weekly private/demo-desk --register customer
```

The check should now flag the stock opening and return exit status 1, indicating a finding. With no new corrections, the next weekly pass has no decisions to repeat. Undo the latest approval with

```sh
python3 -m voiceid rollback private/demo-desk
```

Rollback restores the preceding policy and logs a new revision. Repeating the command walks back earlier approvals. It never rewrites a draft, changes a source profile or erases a recorded decision.

## Add a correction from real work

Keep real material separate from the demo. Use a private, owner-controlled folder on a local disk outside the checkout. Save each draft and the writer's approved final as plain text. Supply one corresponding passage per pair. For example, with both files stored in a sibling directory, run

```sh
python3 -m voiceid correct ../my-customer-desk --register customer --before ../original.txt --after ../final.txt
python3 -m voiceid weekly ../my-customer-desk --register customer
```

A single correction remains evidence. A second distinct pair showing the same change can trigger a proposal. An unchanged final can serve as a counterexample. Keep client accounts, unrelated writers, unreviewed machine drafts and evaluation holdouts out of the final examples.

The weekly job only prepares the review. It reads edits added to this folder. It cannot see edits made in an inbox or writing application unless you record them. Run the same command on demand to see the current proposal. Use [local scheduling](schedule.md) for the weekly pass. Keep review and rollback under human control.

## What a review proves

| Field | Meaning |
| --- | --- |
| `support` and `evidence_lines` | Count and line numbers of distinct pairs showing that specific change. |
| `before_lines` | Drafts where the original phrase appears, even if the writer made a different edit. |
| `checked_finals` | Distinct pairs replayed in the selected register, including examples unchanged by the writer. |
| `conflicts` | Accepted final texts the proposed rule would flag. A single conflict blocks approval. Reject the rule or defer it in the desk. |
| `active_conflicts` | Later evidence that disagrees with an existing preference. Inspect the indicated rows and consider rollback. No preference changes silently. |
| `candidate_id` | Binds a decision to the current folder identity, exact source bytes, policy history and proposal. New edits invalidate the old review. |
| `revision` | Number of review and rollback events, including reviews that reject every proposal. |

The loop matches literal token sequences using [the same rules as draft checks](feedback.md). It tolerates spacing, capitalization and apostrophe variants. If two replacements compete for the same phrase, choose at most one. Already approved phrases stay in force until rollback. Rejected proposals stay quiet until additional distinct supporting edits appear. A rolled-back rule is suppressed at its original support level.

This is a regression check on known examples. New phrases can still be wrong in context or inside quotations. Check accuracy and use a [blind comparison](blind-test.md) on fresh writing to assess whether the guidance helps. The process revises an editorial policy without training model weights or assigning an identity score.

## File handling and recovery

- `edits.jsonl` contains the actual before and after text. Append with `correct`. Reviewed bytes must stay intact, including their line endings. Use up to 10,000 pairs, 1,500 tokens per side and 4 MiB per file.
- `weekly.json` contains private phrase evidence, the pending proposal and the history of decisions with UTC times. Its checksum catches accidental changes. Anyone with write access can replace these files. Keep access limited to the writer and authorized reviewers.
- The local lock rejects concurrent changes by cooperating commands. Files are replaced individually. If an interruption clears a proposal before a new edit is saved, check the final line of the log before retrying, then run the review again.
- If the application detects altered history, preserve both files and restore a trusted matching backup or begin a fresh folder. Archive the desk before the state reaches 32 MiB. Keep backups, scheduled reports and all real edits out of Git.
