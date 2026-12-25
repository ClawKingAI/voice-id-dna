# The editorial desk

The desk lets a writer review changes without copying rule IDs or editing JSON. Each private folder belongs to one writer and one register. Keep the fictional studio separate from your own writing.

To start a new customer correspondence folder, run

```sh
python3 -m voiceid desk private/my-customer --register customer
```

To review the included fictional edits after running the demo at its default location, run

```sh
python3 -m voiceid desk private/demo/desk --register customer
```

## Record an edit

Choose `1`. Use `P` for two single lines or `F` for two UTF-8 text files. Enter the original first and the revision second. For longer passages, enter file paths without surrounding quotes. Use regular files up to 256 KiB, with up to 1,500 tokens on each side.

Check the preview and type `save` to record the complete pair. The preview abbreviates long passages. Press Enter at the confirmation to cancel. Only save writing and revisions you have permission to use. Your local terminal may retain text in scrollback.

## Review and decide

Choose `2`. Each suggestion shows the original wording, the proposed change, how many distinct examples support it and which lines to review in the folder's private `edits.jsonl`. The preview shows before and after excerpts from the first two supporting edits and the first conflicting final version, if any. Up to three active preferences with conflicts also show one example each. Each excerpt contains up to 96 source characters around the relevant wording. An ellipsis marks omitted context. Check the cited line in your private file for the full text. These excerpts can contain private details, so review them away from shared screens and recordings.

| Key | Effect |
| --- | --- |
| A | Mark the suggestion for approval. Conflicts with final wording block approval. |
| R | Mark the suggestion for rejection. Additional evidence can bring it back. |
| D | Leave just this suggestion undecided and move on. |
| Enter | Cancel the whole review and discard provisional choices. |

After choosing for every suggestion, check the totals and type `apply`. Until then, no choices take effect. For example, choose `A`, `D`, `R`, then `apply` to approve the first suggestion, leave the second open and reject the third. Deferred suggestions remain available in the next review. If you approve a different replacement for the same phrase, that active preference takes priority and hides the deferred alternative until the approval is undone.

Deferring every suggestion leaves the revision number unchanged. A changed proposal requires fresh review. The desk refreshes suggestions when it redraws the menu. A scheduled review can prepare suggestions, but only a confirmed decision activates a preference.

## Inspect and restore

Choose `3` to read active guidance. Choose `4` and type `undo` to restore the policy preceding the latest approval while retaining the history. A warning appears if a later revision keeps wording an active preference would flag. Check those lines before deciding whether to restore an earlier policy.

Use `Q` to exit. Ending input also closes the desk. Previously saved pairs and confirmed decisions persist. To use these preferences with a matching writing profile, supply `--home private/my-customer --register customer` to `check` or `brief`.

The desk writes the edit log and review history locally. Treat the entire folder as private. To display plain text, set `NO_COLOR=1`. Piped output automatically uses plain text.
