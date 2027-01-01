<p align="center">
  <img src="docs/showcase/banner.png" width="100%" alt="voice-id-dna · Teach an assistant how you write.">
</p>

<p align="center">
  <img src="https://img.shields.io/badge/Repository-Public-455564?style=flat-square" alt="Repository · Public">
  <img src="https://img.shields.io/badge/Files-Python-0969da?style=flat-square" alt="Files · Python">
</p>

<p align="center">
  <a href="https://github.com/ClawKingAI/voice-id-dna">⭐ Star this repo</a>
  &nbsp; · &nbsp; <a href="https://davidmorgan.pro/">Built by David Morgan</a>
  &nbsp; · &nbsp; <a href="https://davidmorgan.pro/blog">Blog</a>
</p>

<p align="center">
  <img src="media/writing-signature.gif" width="800" alt="Writing signature demonstration">
  <br><sub>Writing signature demonstration</sub>
</p>

<p align="center">
  <img src="https://skillicons.dev/icons?i=py,js,html" height="38" alt="Python, JavaScript, HTML">
</p>

## Table of contents

[How it works](#how-it-works) · [Commercial Services](#commercial-services) · [Getting Started](#getting-started) · [Harness compatibility](#harness-compatibility) · [Project guide](#project-guide) · [More from David Morgan](#more-from-david-morgan)

## How it works

A set of writing samples becomes a reusable voice profile. Compare a new draft with the originals, then use your corrections to refine the next one.

## Commercial Services

[Contact David Morgan](https://davidmorgan.pro/card) about writing profiles and editorial systems.

## Getting Started

Open [Start here](START-HERE.md). Choose a few pieces you wrote for a similar audience and keep a separate sample for comparison.

## Harness compatibility

The project guide describes using a writing profile in an agent environment. Keep source samples local unless sharing is authorized.

For Claude Code, Codex, Cursor, Gemini/Antigravity, Hermes or OpenClaw, start with the relevant instructions below or supply this README as context. Only use tools and files approved for that environment. A guide alone does not establish a tested integration.

## Project guide

# Voice ID DNA

Give your AI agent a few things you wrote. It builds a reusable writing skill from your examples and uses it to draft something new in your voice.

## Start with your AI agent

Copy this into Codex, Claude Code or another agent that can work with files on your computer. You can leave the app closed.

```text
Use https://github.com/ClawKingAI/voice-id-dna and follow START-HERE.md.
Ask what I write and which local samples or profile to use.
Build my reusable writing skill privately on this computer.
Use it to draft one piece, show me where you saved it,
and tell me how to use it again. Keep my samples out of chat and Git.
```

Your agent will ask which writing to use. Try a few posts you wrote yourself, or say “try the demo” to use fictional examples. The local analyzer needs Python 3.10 or later.

Your agent writes a first draft and saves a private folder called `my-writing-voice`. Keep the two files inside it together. `SKILL.md` tells your agent how to write for you. `references/voice.md` holds the patterns measured from your examples.

**Next time**, point your agent to the saved skill and say “Use my writing skill to turn these notes into a post.”

The analyzer runs locally. Your agent may use a cloud model. Keep sensitive originals out of chat and check what your agent shares before giving it file access.

[Instructions for the agent](START-HERE.md) · [Choose writing samples](docs/imports.md) · [Try the demo](#try-the-demo) · [See the evidence](#put-it-to-the-test)

![Voice ID DNA. Your writing, in focus.](media/cover.png)

## When to open Studio

Already writing with an agent? Keep using it. Open Studio when you want to see what the analysis found, compare two drafts without knowing which is which, or decide which corrections should stick.

For example, your assistant keeps writing “at your earliest convenience.” You keep changing it to “when you can.” Studio can show the repeated edit and let you approve it for customer emails while leaving essays alone. To reuse approved changes in a personal skill, ask your agent to rebuild it with the approved review folder. The two tools do not automatically sync.

[Open Studio](#open-the-app) · [Watch the weekly review](#what-changes-each-week) · [Work with an editor](#work-with-an-editor) · [Explore 33 writing signals](docs/metrics.md)

## Open the app

![Studio shows the copyable agent prompt, a customer writing profile and two changes awaiting review](media/studio.jpg)

[Download the source](https://github.com/ClawKingAI/voice-id-dna/archive/refs/heads/main.zip) and unzip it.

- On a Mac, double-click `Open Voice ID DNA.command`. The launcher builds the local app. The first build requires macOS 13 or later, Apple’s Command Line Tools and Python 3.10+. Keep Python installed to run the app.
- On other computers, run `python3 -B -m voiceid.server` in the project folder. Open the one-time link on that computer.
- To explore without installing anything, open `demo/index.html` from the unzipped folder. This short example uses fictional writing and forgets your changes when you reload.

[Setup and storage guide](docs/studio.md) · [Import formats](docs/imports.md) · [How the measurements work](docs/metrics.md)

### See a correction carry over

In Studio, start in Demo with Customer message selected. Open Weekly review and approve the shorter opening. Studio shows what happens to a different message. Select Undo last approval to see the old wording return.

| What you want to do | Where to start |
| --- | --- |
| Study your own writing | In My writing, paste individual pieces or drop text and Markdown files. Writing profile shows the source passages, measurements and exportable guide. |
| Teach a recurring edit | Save the original and your revision in Corrections. Weekly review shows repeated changes and exceptions before you decide. |
| Check a new message | Draft preview applies approved wording. Save for review keeps the original, the checked text and any edits you make. |
| Choose between two drafts | Blind comparison hides the names until you choose A, B, equally good or neither. Edit each draft and record whether you would publish it. |

Before importing unpublished writing, open Privacy & storage and choose Show folder location. Studio stores unencrypted files locally. Anyone with access to the files can read them. Keep the folder, exports and backups off shared drives.

## Work with an editor

A staff member can review a board memo without opening your essays. In Team access, select a workspace, an audience and a role. Each invitation covers that one audience on this computer. Staff can check a draft and save their edits. Editors can also recommend changes. Creators and executives can approve and undo them.

![The owner opens a saved customer note and compares the original, the wording after two approved changes and the reviewer’s own edit](media/handoff.jpg)

In this example, two preferences shorten the message. The reviewer adds the pickup location. Studio keeps the reviewer’s addition separate from the rules a writer approved.

[Share one audience](docs/studio.md#share-one-audience) · [Reopen a saved draft](docs/studio.md#reopen-a-saved-draft) · [Remove one sample](docs/studio.md#remove-one-sample)

## What changes each week

A studio owner cuts “We’re excited to announce” from three customer emails. Studio checks for changes on Mondays at 9 a.m. local time while open, or when you return. The review desk shows the edits and any exceptions. Approve the suggestion and the next customer draft flags the phrase. It stays out of essays and board memos.

[![Three corrections become a proposed rule. The writer decides.](media/learning-from-edits.gif)](media/learning-from-edits.mp4)

[Watch the full film · 12 seconds](media/learning-from-edits.mp4) · [See the three edits](examples/edits.jsonl) · [Schedule a weekly review](docs/schedule.md)

The review looks at revisions you record locally. It checks suggestions against previous final drafts. Approve, reject or defer each change. A conflicting example blocks approval. You can restore an earlier version. The system updates editing rules and leaves your original writing untouched.

## Try the demo

Open [demo/index.html](demo/index.html) from your local copy. Switch between four audiences. Approve a change and see how it affects the next customer draft. Undo it or reset the example. On GitHub, the link shows the HTML source.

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


## More from David Morgan

<p align="center">
  <a href="https://davidmorgan.pro/">Website</a> &nbsp; · &nbsp;
  <a href="https://davidmorgan.pro/blog">Blog</a> &nbsp; · &nbsp;
  <a href="https://davidmorgan.pro/card">Digital card</a>
</p>

<p align="center">
  <a href="https://x.com/davidmorgan_pro"><img src="https://cdn.simpleicons.org/x/828a95" width="25" height="25" alt="X"></a> &nbsp;
  <a href="https://www.instagram.com/david_morgan_pro"><img src="https://cdn.simpleicons.org/instagram/E4405F" width="25" height="25" alt="Instagram"></a> &nbsp;
  <a href="https://www.linkedin.com/in/david-morgan-05a66b206/"><img src="https://skillicons.dev/icons?i=linkedin" width="25" height="25" alt="LinkedIn"></a> &nbsp;
  <a href="https://www.tiktok.com/@david.morgan.pro"><img src="https://cdn.simpleicons.org/tiktok/828a95" width="25" height="25" alt="TikTok"></a> &nbsp;
  <a href="https://www.youtube.com/@davidmorgan2821"><img src="https://cdn.simpleicons.org/youtube/FF0033" width="25" height="25" alt="YouTube"></a> &nbsp;
  <a href="https://www.facebook.com/david.mo.554585"><img src="https://cdn.simpleicons.org/facebook/1877F2" width="25" height="25" alt="Facebook"></a> &nbsp;
  <a href="https://github.com/ClawKingAI"><img src="https://cdn.simpleicons.org/github/828a95" width="25" height="25" alt="GitHub"></a>
</p>

<p align="center">
  <a href="https://github.com/ClawKingAI/voice-id-dna">⭐ Star this repo</a>
</p>
