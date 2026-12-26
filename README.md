![Voice ID DNA. Your writing, in focus.](media/cover.png)

# Voice ID DNA

Keep the way you write. Teach your tools what you keep changing.

Voice ID DNA builds a writing guide from your own posts, chapters, transcripts and messages. It shows how your style shifts with your audience. When you make the same edit twice, it can ask whether that change should guide future drafts.

Offline · 33 writing signals · Python 3.10+ · No API keys · You approve every rule

[Open the app](#open-the-app) · [Try the demo](#try-the-demo) · [Study your writing](#study-your-writing) · [Review changes](docs/desk.md) · [Connect a writing assistant](skills/voice-id-dna/SKILL.md) · [See the evidence](#put-it-to-the-test)

## Open the app

![The Voice ID DNA studio with a writing signature, four audiences and two proposed changes](media/studio.jpg)

On a Mac, [download the source](https://github.com/ClawKingAI/voice-id-dna/archive/refs/heads/main.zip), unzip it and double-click `Open Voice ID DNA.command`. The launcher builds a local Mac app. The first build needs macOS 13+, Apple’s Command Line Tools and Python 3.10+. The app also uses Python when it runs. For other computers, run `python3 -B -m voiceid.server` and open the one-time local link. [Read the setup guide](docs/studio.md).

Start in Demo. Open Weekly review, approve the shorter opening and see the result on a different message. Undo the decision to see what changes back.

| In Studio | What you can do |
| --- | --- |
| My writing | Paste original pieces or drop plain text and Markdown files. See your guide, measurements and the passages behind them. |
| Corrections | Save your draft and your edit. Review repeated changes and exceptions before approving any preference. |
| Draft preview | Apply the approved wording to a fresh draft. Read the original and edited versions side by side. |
| Team access | Give a trusted local reviewer a temporary code. Staff submit edits, editors recommend changes, and creators and executives can approve them. |
| Blind comparison | Choose A, B, equally good or neither. Edit each version and record whether you would publish it before learning which is which. |

Studio keeps both workspaces on this computer in unencrypted files. Every invited reviewer can read both workspaces. Shared folders, synced downloads and backups can expose copies. Check Privacy & storage before importing unpublished writing. Studio has no cloud account, remote collaboration or automatic publishing.

## What changes each week

A studio owner cuts “We’re excited to announce” from three customer emails. On Monday, the review desk shows those edits and any exceptions. Approve the suggestion and the next customer draft flags the phrase. It stays out of essays and board memos.

[![Three corrections become a proposed rule. The writer decides.](media/learning-from-edits.gif)](media/learning-from-edits.mp4)

[Watch the full film · 12 seconds](media/learning-from-edits.mp4) · [See the three edits](examples/edits.jsonl) · [Schedule a weekly review](docs/schedule.md)

The review looks at revisions you record locally. It checks suggestions against previous final drafts. Approve, reject or defer each change. A conflicting example blocks approval. You can restore an earlier version. The system updates editing rules and leaves your original writing untouched.

## Try the demo

Open [demo/index.html](demo/index.html) from your local copy. Switch between four audiences. Approve a change and see how it affects the next customer draft. Undo it or reset the example. The browser example uses fictional writing and saves nothing. GitHub shows the source of HTML files.

For the real analysis and a saved review, run these commands from the project folder. The first command creates a new folder. To repeat it with other data, choose a fresh destination with `--out`.

```bash
python3 -m voiceid demo
python3 -m voiceid desk private/demo/desk --register customer
```

Choose 2 to see the evidence. Defer one change, approve another, then type `apply`. Choose 3 to inspect the approved preferences. Choose 4 to undo the last approval.

## One writer, four audiences

| Context | From the fictional studio |
| --- | --- |
| Social post | Ever lose an hour to a handle? |
| Essay | The first time I fired a kiln alone I sat beside the little window in the door until the bricks inside took on the color of an apricot peeled with a knife. |
| Customer note | Your blue jug is on the pickup shelf. |
| Executive memo | Hold the next kiln load until the relay is replaced. |

[![Four sentences turn into a visual writing signature.](media/writing-signature.gif)](media/writing-signature.mp4)

[Watch the full film · 12 seconds](media/writing-signature.mp4) · [Read the sample writing](examples/studio.jsonl) · [Explore the motion source](motion/README.md)

## Study your writing

Start with one writer. Put original documents into folders by audience, such as `social`, `essay`, `customer` and `executive`. Keep that collection and your results outside the checkout. For a real profile use only work you have permission to analyze.

```bash
python3 -m voiceid build ../writing --out ../my-profile
python3 -m voiceid desk ../my-customer-edits --register customer
python3 -m voiceid brief ../my-profile --register customer --home ../my-customer-edits
```

| File | What you get |
| --- | --- |
| `voice.md` | A concise writing guide for each audience, with measured ranges and advice |
| `profile.json` | Portable statistics for reuse in other tools |
| `evidence.md` | A private source index with examples, exceptions and changes over time |
| `evidence.json` | Document measurements, recurring phrases and results for held-out pieces |

Inspect all exports before sharing. Source references, audience labels, correction logs, briefs and phrases can reveal private information. Keep each writer’s profile and editing folder together. The checker verifies context labels, not a person’s identity.

[Import text, Word files, Facebook posts and transcripts](docs/imports.md) · [Understand the 33 signals](docs/metrics.md) · [Explore rhetorical patterns](docs/signature.md)

## Check a promise before you send it

The sample draft promises pickup on July 18. The approved brief gives no date. Run this after the demo to see what needs attention.

```bash
python3 -m voiceid check private/demo/studio examples/draft.txt \
  --register customer --brief examples/brief.json --home private/demo/desk
```

The checker flags a missing instruction, two forbidden phrases and the unsupported date. It preserves required text and protected quotations when applying edit rules. A person still needs to verify meaning and attribution.

Exit code 1 means the brief or an editing rule needs review. Code 2 means the input needs fixing. Style suggestions alone do not change the exit code.

[Write a brief](docs/brief.md) · [Record corrections](docs/feedback.md) · [Trace the learning loop](docs/weekly.md)

## Put it to the test

The fictional studio set reserves 8 of 40 pieces. All eight came closest to their intended context among four choices. Six of eight were closer to their context than to a combined profile. Both customer examples were closer to the combined profile. This exercise measures context separation. It cannot establish authorship or predict which draft the writer would choose.

To test whether the guidance helps, compare two drafts against the same facts. The [blind comparison tool](docs/blind-test.md) hides which is which until the writer records a choice or a tie. Track the edits needed, time to finish, factual errors and the writer’s own reasons.

[Read the method](docs/method.md) · [Run a blind comparison](docs/blind-test.md) · [Privacy and testing](CONTRIBUTING.md)
