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

The complete original README is preserved in [ORIGINAL-README.md](ORIGINAL-README.md).

## Table of Contents

- [What It Is](#what-it-is)
- [How It Works](#how-it-works)
- [What's Included](#whats-included)
- [Getting Started](#getting-started)
- [Compatibility](#compatibility)
- [Commercial Services and Pro Version](#commercial-services-and-pro-version)
- [Six-Skill Orchestration](#six-skill-orchestration)
- [Safety and Fact Rules](#safety-and-fact-rules)
- [License](#license)

## What It Is

Voice ID DNA is a portable writing voice system for creators, authors, business owners and executives. It measures writing by context, cites evidence, preserves human editorial authority and tests on unseen documents. The writing tools run locally, without voice synthesis, account access, remote uploads or paid services.

Give your AI agent a few things you wrote. It builds a reusable writing skill from your examples and uses it to draft something new in your voice. Studio is optional. Open it when you want to see what the analysis found, compare two drafts without knowing which is which, or decide which corrections should stick.

Already writing with an agent? Keep using it. For example, your assistant keeps writing “at your earliest convenience.” You keep changing it to “when you can.” Studio can show the repeated edit and let you approve it for customer emails while leaving essays alone. To reuse approved changes in a personal skill, ask your agent to rebuild it with the approved review folder. The two tools do not automatically sync.

[Open Studio](#open-the-app) · [Watch the weekly review](#what-changes-each-week) · [Work with an editor](#work-with-an-editor) · [Explore 33 writing signals](docs/metrics.md)

## How It Works

1. A writer shares a few original pieces, or says “try the demo” to use the fictional pottery studio examples. The agent asks what the writer wants written, who it is for, and which local samples or profile to use.
2. The local analyzer builds a profile for one writer and one audience, such as social posts, customer messages, essays or executive memos. The agent exports a private `my-writing-voice` folder with `SKILL.md` and `references/voice.md`.
3. The agent drafts one new piece from the facts the writer supplies, shows where the skill was saved, and explains how to use it again. Studio can later inspect evidence, compare drafts and approve corrections. Approved rules are reused only after the writer regenerates the skill.

Every agent starts with [AGENTS.md](AGENTS.md). Harness-specific instructions lead back to that file.

### One writer, four audiences

| Context | From the fictional studio |
| --- | --- |
| Social post | Ever lose an hour to a handle? |
| Essay | The first time I fired a kiln alone I sat beside the little window in the door until the bricks inside took on the color of an apricot peeled with a knife. |
| Customer note | Your blue jug is on the pickup shelf. |
| Executive memo | Hold the next kiln load until the relay is replaced. |

[![Four sentences turn into a visual writing signature.](media/writing-signature.gif)](media/writing-signature.mp4)

[Watch the full film · 12 seconds](media/writing-signature.mp4) · [Read the sample writing](examples/studio.jsonl) · [Explore the motion source](motion/README.md)

### Put it to the test

The fictional studio set reserves 8 of 40 pieces. All eight came closest to their intended context among four choices. Six of eight were closer to their context than to a combined profile. Both customer examples were closer to the combined profile. This exercise measures context separation. It cannot establish authorship or predict which draft the writer would choose.

To test whether the guidance helps, compare two drafts against the same facts. The [blind comparison tool](docs/blind-test.md) hides which is which until the writer records a choice or a tie. Track the edits needed, time to finish, factual errors and the writer’s own reasons.

[Read the method](docs/method.md) · [Run a blind comparison](docs/blind-test.md) · [Privacy and testing](CONTRIBUTING.md)

## What's Included

### Skills

| Skill | Purpose |
| --- | --- |
| [Voice ID DNA](skills/voice-id-dna/SKILL.md) | Build or apply a writer's Voice ID DNA profile, draft in a specific writing context, check copy against a factual brief, or review preferences learned from authorized edits. Use for written language only. |

### Scripts

| Script | Purpose |
| --- | --- |
| [Convert](scripts/agent-ready/convert.sh) | Generates harness files and [adapters](adapters/) from one source |
| [Install](scripts/agent-ready/install.sh) | Auto-detects installed tools and installs skills |
| [Check](scripts/agent-ready/check_standard.py) | Checks this repository against the agent-ready standard |
| `python3 -m voiceid` | Local command-line tools: demo, build, skill, brief, check, desk, corrections, weekly review, rollback and schedule |
| [Open Voice ID DNA.command](Open%20Voice%20ID%20DNA.command) | Mac launcher that builds and opens the local Studio app |
| `python3 -B -m voiceid.server` | Serves Studio on loopback for computers that are not using the Mac launcher |
| [macos/build.sh](macos/build.sh) | Builds the local Mac app |
| [motion/](motion/README.md) | Remotion sources and tests for the two 12-second films |

### Plugins

| Harness | File |
| --- | --- |
| Claude Code | [.claude-plugin/plugin.json](.claude-plugin/plugin.json) |
| Codex CLI and Codex app | [plugin.json](plugin.json), [.codex-plugin/plugin.json](.codex-plugin/plugin.json) |
| Cursor | [.cursor-plugin/plugin.json](.cursor-plugin/plugin.json) |
| Gemini CLI | [gemini-extension.json](gemini-extension.json) |
| Antigravity | [.antigravity-plugin/plugin.json](.antigravity-plugin/plugin.json) |
| Hermes | [adapters/hermes/plugin/plugin.yaml](adapters/hermes/plugin/plugin.yaml) |

### Studio, demo and documents

| Item | Purpose |
| --- | --- |
| [START-HERE.md](START-HERE.md) | Agent setup guide for creating and reusing a private writing skill |
| [demo/index.html](demo/index.html) | Offline fictional example that forgets changes on reload |
| [studio/](docs/studio.md) | Optional local app for evidence, comparison, weekly review and team roles |
| [docs/](docs/) | Imports, metrics, method, brief, feedback, weekly review, schedule, studio and blind test |
| [examples/](examples/) | Fictional studio samples, draft, brief and edits |
| [CONTRIBUTING.md](CONTRIBUTING.md) | Tests, privacy and what belongs to the writer |

## Getting Started

Prerequisites: Python 3.10 or later. The analyzer needs no packages or API keys. Node 22 or later is used for the example, Studio interface and motion tests. A Mac Studio build needs macOS 13 or later and Apple’s Command Line Tools. The conversion and installation scripts require Python 3.10 or later.

Clone the repository.

    git clone https://github.com/ClawKingAI/voice-id-dna.git
    cd voice-id-dna

Opening the cloned repository in an agent needs no extra installation: the active harness files are already included. To use its skills elsewhere, preview and run the installer:

    bash scripts/agent-ready/install.sh --list
    bash scripts/agent-ready/install.sh --dry-run
    bash scripts/agent-ready/install.sh

The installer auto-detects tools. Select one tool with --tool followed by its name, or install into another project with --project /path/to/project. It stops instead of overwriting different existing files.

Regenerate all harness files after changing [agent-ready.json](agent-ready.json), [AGENTS.md](AGENTS.md), or a skill:

    bash scripts/agent-ready/convert.sh
    bash scripts/agent-ready/convert.sh --check

### Claude Code

Open this folder and start Claude Code; it reads [CLAUDE.md](CLAUDE.md). To install the skills for your user:

    bash scripts/agent-ready/install.sh --tool claude-code

To install as a plugin:

    claude plugin marketplace add ClawKingAI/voice-id-dna
    claude plugin install voice-id-dna@voice-id-dna-marketplace

### Codex CLI

Open this folder and start Codex; it reads [AGENTS.md](AGENTS.md) and discovers skills in [.agents/skills](.agents/skills/). To install the skills for your user:

    bash scripts/agent-ready/install.sh --tool codex

To register this repository as a plugin marketplace:

    codex plugin marketplace add ClawKingAI/voice-id-dna

### Codex app

Codex app and the ChatGPT desktop app use the same project instructions and skills. Open this repository, or run:

    bash scripts/agent-ready/install.sh --tool codex-app

Alternatively, restart the desktop app after opening a repository that contains [.agents/plugins/marketplace.json](.agents/plugins/marketplace.json), then choose the plugin from the Plugins Directory.

### Cursor

Open this folder in Cursor; it reads [AGENTS.md](AGENTS.md) and [.cursor/rules/agent-ready.mdc](.cursor/rules/agent-ready.mdc). To install the skills for your user:

    bash scripts/agent-ready/install.sh --tool cursor

### Gemini CLI

Open this folder; Gemini CLI reads [GEMINI.md](GEMINI.md). From the repository root, install the extension or the skills:

    gemini extensions install .
    bash scripts/agent-ready/install.sh --tool gemini-cli

Choose one of these installation methods.

### Antigravity

Open this folder in Antigravity; it reads [AGENTS.md](AGENTS.md) and discovers [.agents/skills](.agents/skills/). To install the whole repository as a plugin, or install only its skills:

    agy plugin install .
    bash scripts/agent-ready/install.sh --tool antigravity

Choose one of these installation methods.

### Hermes

Launch Hermes inside this repository and trust its project skills when prompted:

    hermes skills trust

To install the skills for your user:

    bash scripts/agent-ready/install.sh --tool hermes

### OpenClaw

Use this repository as an OpenClaw workspace to load its [AGENTS.md](AGENTS.md) and [skills](skills/), or copy the skills into your existing OpenClaw workspace:

    bash scripts/agent-ready/install.sh --tool openclaw

For a custom workspace, add --project /path/to/workspace. The installer does not replace an existing OpenClaw identity or personality.

### OpenCode

Open this folder in OpenCode; it reads [AGENTS.md](AGENTS.md) and [opencode.json](opencode.json). To install the skills for your user:

    bash scripts/agent-ready/install.sh --tool opencode

### Any agent

Tell the agent: "Read AGENTS.md at the root of this repository and follow its loading order." An agent that supports Agent Skills but was not detected can use:

    bash scripts/agent-ready/install.sh --tool any

### Other agents

GitHub Copilot, Windsurf, Cline, Continue, Roo Code, Aider and Zed also have instruction files. Install into another project by naming the tool:

    bash scripts/agent-ready/install.sh --tool copilot --project /path/to/project

Aider loads its instructions with aider --read CONVENTIONS.md.

### Use this repository

Start with the prompt in [Start with your AI agent](#start-with-your-ai-agent) and follow [START-HERE.md](START-HERE.md). For a rehearsal with no personal writing, create a fresh private directory outside the checkout, then run:

```sh
python3 -m voiceid build examples/studio.jsonl --out "$PRIVATE/profile"
python3 -m voiceid skill "$PRIVATE/profile" --register customer --out "$PRIVATE/my-writing-voice"
```

### Open the app

![Studio shows the copyable agent prompt, a customer writing profile and two changes awaiting review](media/studio.jpg)

[Download the source](https://github.com/ClawKingAI/voice-id-dna/archive/refs/heads/main.zip) and unzip it.

- On a Mac, double-click `Open Voice ID DNA.command`. The launcher builds the local app. The first build requires macOS 13 or later, Apple’s Command Line Tools and Python 3.10+. Keep Python installed to run the app.
- On other computers, run `python3 -B -m voiceid.server` in the project folder. Open the one-time link on that computer.
- To explore without installing anything, open `demo/index.html` from the unzipped folder. This short example uses fictional writing and forgets your changes when you reload.

[Setup and storage guide](docs/studio.md) · [Import formats](docs/imports.md) · [How the measurements work](docs/metrics.md)

#### See a correction carry over

In Studio, start in Demo with Customer message selected. Open Weekly review and approve the shorter opening. Studio shows what happens to a different message. Select Undo last approval to see the old wording return.

| What you want to do | Where to start |
| --- | --- |
| Study your own writing | In My writing, paste individual pieces or drop text and Markdown files. Writing profile shows the source passages, measurements and exportable guide. |
| Teach a recurring edit | Save the original and your revision in Corrections. Weekly review shows repeated changes and exceptions before you decide. |
| Check a new message | Draft preview applies approved wording. Save for review keeps the original, the checked text and any edits you make. |
| Choose between two drafts | Blind comparison hides the names until you choose A, B, equally good or neither. Edit each draft and record whether you would publish it. |

Before importing unpublished writing, open Privacy & storage and choose Show folder location. Studio stores unencrypted files locally. Anyone with access to the files can read them. Keep the folder, exports and backups off shared drives.

### Work with an editor

A staff member can review a board memo without opening your essays. In Team access, select a workspace, an audience and a role. Each invitation covers that one audience on this computer. Staff can check a draft and save their edits. Editors can also recommend changes. Creators and executives can approve and undo them.

![The owner opens a saved customer note and compares the original, the wording after two approved changes and the reviewer’s own edit](media/handoff.jpg)

In this example, two preferences shorten the message. The reviewer adds the pickup location. Studio keeps the reviewer’s addition separate from the rules a writer approved.

[Share one audience](docs/studio.md#share-one-audience) · [Reopen a saved draft](docs/studio.md#reopen-a-saved-draft) · [Remove one sample](docs/studio.md#remove-one-sample)

### What changes each week

A studio owner cuts “We’re excited to announce” from three customer emails. Studio checks for changes on Mondays at 9 a.m. local time while open, or when you return. The review desk shows the edits and any exceptions. Approve the suggestion and the next customer draft flags the phrase. It stays out of essays and board memos.

[![Three corrections become a proposed rule. The writer decides.](media/learning-from-edits.gif)](media/learning-from-edits.mp4)

[Watch the full film · 12 seconds](media/learning-from-edits.mp4) · [See the three edits](examples/edits.jsonl) · [Schedule a weekly review](docs/schedule.md)

The review looks at revisions you record locally. It checks suggestions against previous final drafts. Approve, reject or defer each change. A conflicting example blocks approval. You can restore an earlier version. The system updates editing rules and leaves your original writing untouched.

### Try the demo

Open [demo/index.html](demo/index.html) from your local copy. Switch between four audiences. Approve a change and see how it affects the next customer draft. Undo it or reset the example. On GitHub, the link shows the HTML source.

For the real analysis and a saved review, run these commands from the project folder. The first command creates a new folder. To repeat it with other data, choose a fresh destination with `--out`.

```bash
python3 -m voiceid demo
python3 -m voiceid desk private/demo/desk --register customer
```

Choose 2 to see the evidence. Defer one change, approve another, then type `apply`. Choose 3 to inspect the approved preferences. Choose 4 to undo the last approval.

### Study your writing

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

### Check a promise before you send it

The sample draft promises pickup on July 18. The approved brief gives no date. Run this after the demo to see what needs attention.

```bash
python3 -m voiceid check private/demo/studio examples/draft.txt \
  --register customer --brief examples/brief.json --home private/demo/desk
```

The checker flags a missing instruction, two forbidden phrases and the unsupported date. It preserves required text and protected quotations when applying edit rules. A person still needs to verify meaning and attribution.

Exit code 1 means the brief or an editing rule needs review. Code 2 means the input needs fixing. Style suggestions alone do not change the exit code.

[Write a brief](docs/brief.md) · [Record corrections](docs/feedback.md) · [Trace the learning loop](docs/weekly.md)

## Compatibility

Compatibility below means the repository ships the file format documented by that harness. The task ledger records that a fresh agent followed the README with a fictional example and built a reusable skill. Automatic installation and cross-provider behavior remain untested. Runtime testing of Claude Code, Codex CLI, Codex app, Cursor, Gemini CLI, Antigravity, Hermes, OpenClaw, OpenCode, GitHub Copilot, Windsurf, Cline, Continue, Roo Code, Aider and Zed harness files has not been performed in this repository.

| Agent harness | Instructions | Skills or packaging |
| --- | --- | --- |
| Claude Code | [CLAUDE.md](CLAUDE.md) | [.claude/skills](.claude/skills/), [.claude-plugin/plugin.json](.claude-plugin/plugin.json) |
| Codex CLI | [AGENTS.md](AGENTS.md) | [.agents/skills](.agents/skills/), [.codex-plugin/plugin.json](.codex-plugin/plugin.json) |
| Codex app | [AGENTS.md](AGENTS.md) | [.agents/skills](.agents/skills/), [.agents/plugins/marketplace.json](.agents/plugins/marketplace.json) |
| Cursor | [.cursor/rules/agent-ready.mdc](.cursor/rules/agent-ready.mdc) | [.cursor-plugin/plugin.json](.cursor-plugin/plugin.json) |
| Gemini CLI | [GEMINI.md](GEMINI.md) | [gemini-extension.json](gemini-extension.json) |
| Antigravity | [AGENTS.md](AGENTS.md) | [.antigravity-plugin/plugin.json](.antigravity-plugin/plugin.json) |
| Hermes Agent | [AGENTS.md](AGENTS.md) | [.agents/skills](.agents/skills/), [Hermes plugin](adapters/hermes/plugin/plugin.yaml) |
| OpenClaw | [AGENTS.md](AGENTS.md) | [skills](skills/) |
| OpenCode | [AGENTS.md](AGENTS.md) | [opencode.json](opencode.json) |
| Any agent | [AGENTS.md](AGENTS.md) | [plugin.json](plugin.json) |
| GitHub Copilot | [.github/copilot-instructions.md](.github/copilot-instructions.md) | [Project installer](scripts/agent-ready/install.sh) |
| Windsurf | [.windsurf/rules/agent-ready.md](.windsurf/rules/agent-ready.md) | [Project installer](scripts/agent-ready/install.sh) |
| Cline | [.clinerules/agent-ready.md](.clinerules/agent-ready.md) | [Project installer](scripts/agent-ready/install.sh) |
| Continue | [.continue/rules/agent-ready.md](.continue/rules/agent-ready.md) | [Project installer](scripts/agent-ready/install.sh) |
| Roo Code | [.roo/rules/agent-ready.md](.roo/rules/agent-ready.md) | [Project installer](scripts/agent-ready/install.sh) |
| Aider | [CONVENTIONS.md](CONVENTIONS.md) | [Project installer](scripts/agent-ready/install.sh) |
| Zed | [AGENTS.md](AGENTS.md) | [Adapter documentation](adapters/README.md) |

## Commercial Services and Pro Version

- Commercial services: [BLANK: ask David: does Voice ID DNA offer commercial services, and if so what are they?]
- Pro version: [BLANK: ask David: is there a Voice ID DNA Pro version, and what does it include?]
- Pricing: [BLANK: ask David: what approved prices apply to Voice ID DNA, if any?]
- Contact: [BLANK: ask David: what approved contact should this repository list?]

The writing tools in this repository run locally, without paid services.

## Six-Skill Orchestration

This repository can be used within the single-business workflow described in [ORCHESTRATION.md](ORCHESTRATION.md). That workflow keeps one shared business profile and connects Voice ID DNA, Audience ID DNA, Messaging DNA, RightLead, SourceCut and Vision Skillz Studio.

Voice ID DNA takes the owner's writing and speaking samples from the shared business profile and produces a voice profile: word choice, sentence length, tone, phrases the owner uses, and phrases the owner would never use. Later skills use that voice profile for written or spoken output, except exact quotes from recordings. For a stack job, Audience ID DNA selects the reader and Messaging DNA supplies `message-brief.md`; Voice ID DNA then drafts in the matching writing context. See [Create the brief and write](skills/voice-id-dna/SKILL.md#create-the-brief-and-write).

## Safety and Fact Rules

Use only facts, prices, reviews, and numbers the owner gives you. If something is missing, leave it clearly marked blank and ask the owner for it. Don't make anything up. Never invent customer quotes, testimonials, ratings, user counts, awards, or logos. Fabricated reviews are illegal.

Nothing is sent, posted, published or purchased without the owner's explicit approval. Do not include secrets or personal information. Check finished deliverables on a phone-sized screen.

Keep source files, profiles, evidence and generated skills outside version control in a private local folder. Use only samples the writer designates. Never infer someone’s identity, beliefs or experiences from their style. Studio stores unencrypted files locally. Anyone with access to the files can read them. For any piece written for David Morgan, apply "David's fact rule on every path" in [the Voice ID DNA skill](skills/voice-id-dna/SKILL.md).

## License

[BLANK: ask David: which license applies to Voice ID DNA? This repository has no LICENSE file.]
