# Agent adapters

Generated from [agent-ready.json](../agent-ready.json), [AGENTS.md](../AGENTS.md), and the repository's canonical skills by running bash scripts/agent-ready/convert.sh.

Each adapters/<harness>/ folder mirrors that harness's native layout, following the Executor Protocol adapter convention. The same files are also generated at their active locations in the repository root, so an agent opening a fresh clone finds them immediately.

Relative links inside adapter snapshots retain the meaning they have at the original native location. Edit the source files, not these generated copies.

| Adapter | Native instructions |
| --- | --- |
| agents | Shared Agent Skills and portable plugin |
| claude-code | [CLAUDE.md](claude-code/CLAUDE.md) |
| codex | [AGENTS.md](codex/AGENTS.md) |
| cursor | [Cursor rule](cursor/.cursor/rules/agent-ready.mdc) |
| gemini | [GEMINI.md](gemini/GEMINI.md) |
| gemini-extensions | [Gemini extension](gemini-extensions/gemini-extension.json) |
| antigravity | [Antigravity plugin](antigravity/.antigravity-plugin/plugin.json) |
| hermes | [Hermes plugin manifest](hermes/plugin/plugin.yaml) |
| openclaw | [OpenClaw instructions](openclaw/AGENTS.md) |
| opencode | [OpenCode configuration](opencode/opencode.json) |
| github-copilot | [Copilot instructions](github-copilot/.github/copilot-instructions.md) |
| windsurf | [Windsurf rule](windsurf/.windsurf/rules/agent-ready.md) |
| cline | [Cline rule](cline/.clinerules/agent-ready.md) |
| continue | [Continue rule](continue/.continue/rules/agent-ready.md) |
| roo | [Roo Code rule](roo/.roo/rules/agent-ready.md) |
| aider | [Aider conventions](aider/CONVENTIONS.md) |
| zed | [Zed instructions](zed/AGENTS.md) |

Zed reads the root AGENTS.md directly. No root .rules file is added because Zed gives .rules priority over AGENTS.md.
