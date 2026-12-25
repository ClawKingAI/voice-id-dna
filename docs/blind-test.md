# Would the writer use this draft?

The pottery examples are fictional. Use them to check the mechanics. An owner's judgment requires a separate, consented trial with real writing.

## Compare two real drafts locally

Give the writer the same factual brief for both drafts. Prepare one draft before applying voice guidance and another afterward. The tool compares supplied drafts. It cannot tell whether both writers followed the same brief. Remove labels and identifying details from the drafts before you begin. Keep the full trial folder private.

Use two distinct UTF-8 text files up to 1 MiB each. Choose a new, unused folder for the trial.

```sh
python3 -m voiceid.blind prepare --previous private/before.txt --revised private/after.txt --out private/trial
```

The tool shuffles the order and writes `private/trial/review.txt`. Show only this file and the original brief to the authorized reviewer. Preserve the packet exactly as written. Keep the order key in `.key.json` away from the reviewer. The packet omits filenames and methods, but the writing itself may still reveal them.

After the writer has chosen, record their actual answer. The command below illustrates a choice of B. Use A, B or tie in either case. Use a short reason without private details because shell history can retain command arguments.

```sh
python3 -m voiceid.blind choose private/trial --pick B --reason "The opening sounds like me."
```

The tool checks the packet against the key, saves one choice in `decision.json`, then reveals which draft was which. Keep the decision with the packet. If both drafts fail the factual checks below, record that outcome separately and leave the trial unvoted. A tie means equal preference.

This offline record supports one vote per intact trial folder. It checks for changed packet bytes and a mismatched order key. It cannot authenticate the writer or prevent a person who controls the folder from replacing all records. The result is a preference for one brief. No writing preference is activated automatically.

## Before generating drafts

1. Recruit writers who can review their own work. For a pilot, aim for at least three in each group of interest. A writer can contribute more than one register. Record who actually took part, using private codes.
2. Freeze the corpus, tool versions, rubric, prompts, number of attempts and exclusions. Keep revisions, reposts and excerpts of a work together. Reserve complete works before building profiles. Keep them out of generation, including examples and retrieval. Keep factual briefs separate from prose.
3. Write four new briefs per writer and register. Include a familiar topic, a new topic, an awkward correction and a case where a tempting claim lacks evidence. Give every method the same audience, length range, allowed facts, required wording and constraints.
4. Pick a comparison track in advance. Test all four tools on the same Facebook posts where supported. For letters, essays and executive memos, compare methods that accept equivalent material. Record unsupported cases separately. Never enter them as losses.

## Run the comparison

Build a profile with each applicable method using its documented workflow. Record any manual input, trimming or reformatting and time spent. Give each the same training text and the same opportunity for owner guidance. Include a plain brief without a profile as a control.

- [psyd3x/voice-dna](https://github.com/psyd3x/voice-dna)
- [markkirby125/kirby-voice-dna-extractor](https://github.com/markkirby125/kirby-voice-dna-extractor)
- [connorreap-blip/voiceprint-skill](https://github.com/connorreap-blip/voiceprint-skill)
- Voice ID DNA

Use the same authorized writing model, settings, prompt structure and output budget in fresh sessions. Change only the profile. Keep the first draft from each attempt, including misses. If testing revisions, run a second round with the same revision allowance for everyone and report it separately. Keep samples and profiles on approved systems.

Have someone other than the writer shuffle the drafts independently for each brief. Save the key privately. Remove product names and metadata. Preserve the copy, paragraph breaks and punctuation. Show the owner the brief and anonymous drafts together. Do not reveal scores or hints from the tools.

## Score before revealing the key

First check the facts. Reject invented promises or experiences, changed quotations, missing mandatory details, copied private passages and unsupported claims. Record each reason and retain these drafts in the denominator. A pleasant style cannot override a failed check.

For each draft the writer records four judgments.

| Measure | 0 | 1 | 2 |
| --- | --- | --- | --- |
| Rhythm | Unfamiliar cadence | A few lines fit | Reads naturally aloud in my voice |
| Word choice | I would replace most of it | Some awkward choices | I would use these words |
| Reasoning | Misses how I develop the idea | Partly familiar | Follows my way of making the point |
| Audience | Wrong relationship or tone | Needs adjustment | Fits how I address this reader |

Ask the owner to choose the one passing draft they would use with least editing. Allow a tie or “none.” Save one reason in their words. This choice is the primary outcome. Keep the four ratings separate for diagnosis.

## Report what happened

For each writer and register report outright picks over eligible briefs, ties, none, factual failures and missing outputs. Report paired wins, losses and ties only for common briefs, recording “neither” separately. Include setup effort and failures. Compare writer-level results before aggregating so prolific writers cannot dominate. Repeat on fresh briefs before making comparative claims. A small pilot measures preferences among the participants. It cannot establish a universal percentage improvement, biological identity or authorship.
