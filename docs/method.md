# How to read a writing profile

A register is a writing context, such as a customer email or an essay. Build one profile per writer. Compare drafts with the intended register. An essay can have a different rhythm from a customer email even when both describe the same event.

## What belongs in the sample

Reserve whole pieces with `role` set to `holdout` before building. The default is `train`. Give related editions and excerpts the same nonempty `group`. A reserved group excludes its training relatives across all registers. Without holdouts, there is no unseen-writing test.

[Import](imports.md) assumes original writing when provenance is absent or blank. It skips explicitly non-original records, empty text, recognized Facebook reshares and posts without text. It removes lines beginning with `>` after whitespace. Author and speaker filters apply when requested. Mixed author labels require selection. Unmarked quotations, ghostwriting and other speakers can survive these checks. Curate the source first.

The [profile builder](../voiceid/profile.py) processes holdouts first. It skips wordless entries and repeated normalized word sequences. A shared run of 12 consecutive words with a holdout excludes an entire training document, even if the passage is boilerplate. For documents of 18 words or more, a second check compares up to 96 hashed four-word sequences per piece. At least eight matches covering at least 75% of the smaller set trigger exclusion. This bounded check can miss paraphrases and repeated material. Review exclusion counts in context. They include files, lines and records.

## How much evidence is there?

Each document contributes one value per [measurement](metrics.md). The register stores the 25th, 50th and 75th percentiles using linear interpolation. A long chapter and a short post each count once.

| Sample label | Minimum evidence |
| --- | --- |
| Sparse | Fewer than 4 pieces or fewer than 160 words |
| Developing | At least 4 pieces and 160 words, below either established threshold |
| Established sample | At least 12 pieces and 1,200 words |

These labels describe sample size. They give no probability of accuracy. Sparse registers retain descriptive ranges but receive no portable [rhetorical suggestions](signature.md). On larger samples, openings, closings and sentence sequences need support from at least two documents and at least a quarter of the register. Repetition within one piece gives no extra votes.

## What a difference means

```text
offset = (observed value − register median) / max(editorial tolerance, 75th percentile − 25th percentile)
```

A tolerance keeps a narrow range from exaggerating tiny changes. In the [studio example](../examples/studio.jsonl), customer messages average 12.125 words per sentence at the median. The middle half spans 12 to 12.5. A draft averaging 18 words gets an offset of about +1.96 because the sentence-length tolerance is 3 words.

Drafts under 25 words and sparse registers receive no style findings. Otherwise the checker highlights up to four differences with absolute offsets of at least 1.25, one per measurement family. These are editing suggestions. [Brief checks](brief.md) and [approved preferences](weekly.md) operate separately.

## What the holdout test measures

For each eligible holdout, the evaluator caps each absolute offset at 3, averages within each of six families, then averages those six results equally. Smaller distances mean closer measured patterns. Missing or sparse target registers count as untested. With at least two eligible registers, the report asks two separate questions.

1. Was the intended register the sole nearest one? Ties earn no credit.
2. Was its distance strictly smaller than the distance to a baseline pooling all training documents?

The fictional studio's eight holdouts all had the expected nearest register. Six also beat the pooled baseline. Both customer examples were closer to the pooled baseline. This small exercise tests context separation. It cannot identify the author or establish that a draft sounds authentic. Use a [blind owner review](blind-test.md) for that judgment.

## What to keep private

`profile.json` and `voice.md` carry aggregate patterns and fixed guidance. Review register names and statistics before sharing. Keep `evidence.json` and `evidence.md` private. They can reveal source locations, recurring phrases, dates and per-document results. A brief that incorporates facts or approved edits can also reveal sensitive wording.
