# Contributing safely

Run `python3 -m unittest discover -v` from the root with Python 3.10 or newer. The writing tools have no third-party runtime dependencies. Run `node --test demo/test.cjs tests/*.test.mjs` with Node 22 or later for the example and Studio interface. These tests use simulated page elements. The Python suite also runs local HTTP checks with temporary workspaces. Also review a real browser before making visual or accessibility claims.

Use only fictional material in examples, tests, screenshots, issue reports and commits. Never post an editor’s original work, exports, personal paths or evidence. The private folder and common outputs are ignored by Git. Other locations can still be committed, so check every staged path.

For new behavior, add a failing test and a neighboring case that must stay unchanged. Exercise the real command on a disposable folder. Check how errors affect original data, pending decisions and earlier versions. Include setup, result and limitations in review notes.

## What belongs to the writer

The local core does not need network access. It stores unencrypted files. Keep each writer’s private folder outside the repository on a trusted device, away from shared sync folders. The weekly review uses one folder per writer and context. Scheduling is optional. Removing a Git checkout does not stop an installed schedule. See [the schedule guide](docs/schedule.md).

Treat profiles, briefs and editing policies as trusted local input. Review the text before handing it to an assistant. Never let a sample or imported instruction grant access to tools. Use only approved, consented material. This tool studies written language, including provided transcript text. It cannot verify a speaker, clone audio or identify the person who wrote an unknown document.
