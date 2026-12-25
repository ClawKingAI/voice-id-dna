# Keep the writer's facts separate from their style

A writing sample tells you how a person sounds. A brief tells you what they can say about this particular order, article or announcement. Use the same brief for drafting and review.

The fictional studio example describes a kiln that is still cooling. The draft promises a pickup on July 18, even though the studio has approved no date.

With the studio profile in `private/studio`, try these two commands from the repository root.

```sh
python3 -m voiceid brief private/studio --register customer --brief examples/brief.json
python3 -m voiceid check private/studio examples/draft.txt --register customer --brief examples/brief.json
```

The brief checks find three blocking wording issues and one date to review. A short correction that clears those four issues is “The kiln is cooling. Please wait for a pickup email.” Style checks may have separate feedback.

## Write a brief

Save one UTF-8 JSON object in a regular, private file. Here is a second example with an approved quotation.

```json
{
  "facts": "The evening workshop has seven seats left. The studio manager supplied the quote below.",
  "required": ["evening workshop"],
  "forbidden": ["guaranteed", "last chance"],
  "protected_quotes": ["“Only 7 seats remain.”"],
  "review_first_person": true
}
```

| Field | How the check works |
| --- | --- |
| `facts` | Required source text. Describe the facts, qualifications and scope for this draft. |
| `required` | Each phrase must appear with the supplied capitalization, punctuation and spaces. A word at either edge needs a word boundary, so “pot” in “potato” does not qualify. |
| `forbidden` | Literal substrings to avoid. Case and runs of whitespace may vary. One finding points to the first occurrence of each phrase. Check again after editing. |
| `protected_quotes` | Every entry must appear exactly. Include the outside quotation marks to protect them as well. Missing text blocks the draft. Word overlap with one of the first 64 passages in double quotation marks may suggest where wording changed. |
| `review_first_person` | Optional. Set to true to flag selected English first-person phrases such as “I remember” for review. Defaults to false. |

The three lists are optional. Each accepts up to 64 distinct strings, at most 2,048 characters each, without leading or trailing whitespace. Facts can be up to 65,536 characters. The file limit is 256 KiB. Duplicate JSON keys, unknown fields, conflicting rules and file symlinks are rejected.

## When a writing preference conflicts with a brief

Required wording and protected quotes take precedence over learned editing preferences. The checker skips a suggestion wherever it overlaps an exact protected passage, even across a line break. The same phrase elsewhere still gets checked. For example, an approved preference to remove “ASAP” leaves the protected quote “Please reply ASAP.” intact while flagging “ASAP” in the writer’s own closing sentence.

## Read findings carefully

A block indicates a literal rule failed. A review item asks for a human decision. The checker compares recognizable numeric forms, including common prices, dates, times and percentages, with values it recognizes in facts, required phrases and protected quotes. It reports each unmatched form once, with the first line number. After 100 review items, check smaller sections. Blocking checks are separate.

A value can appear in the brief and still be misused. A quoted price might belong to another product, an old deadline could be canceled, and “seven” may be flagged differently from “7.” The checker cannot verify truth, attribution, implied claims, negation or equivalent formats. It does not validate calendar dates. Review the draft against the original source before sharing.

The drafting prompt includes the private brief as encoded JSON data. Keep the prompt and findings private. Encoding makes the boundary visible but cannot guarantee how another system will interpret embedded text. Use only trusted briefs and approved destinations.
