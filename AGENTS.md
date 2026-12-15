# AGENTS.md

Instructions for coding agents working in this repository. Read this file, then the skill you are changing.

## What this repository is

The agent skills of the Open Lab for AI Verification, in the open [Agent Skills](https://agentskills.io/specification) format, plus a curated list of outside skills in `README.md`. The repository is also a Claude Code plugin marketplace (`.claude-plugin/`) whose one plugin is the repository itself. Codex and Claude Code pick up the skills while you work here, through `.agents/skills` and `.claude/skills`, which link to `skills/`.

## Layout

| Path | What |
|---|---|
| `skills/<name>/SKILL.md` | One skill: frontmatter and workflow. Optional `references/`, `assets/`, `scripts/` beside it |
| `README.md` | Install, the OLAV skills table, the curated list, the bar |
| `scripts/validate.py` | The spec and repository checks; standard library only |
| `tests/` | Tests for every script |
| `.claude-plugin/` | `marketplace.json` and `plugin.json` |

## Commands

```bash
python3 scripts/validate.py                  # spec and repository checks (offline)
python3 scripts/validate.py --check-urls     # also verify curated skill URLs over the network
python3 -m unittest discover -s tests        # tests
claude plugin validate .                     # optional, if Claude Code is installed
```

## Rules

- Meet the bar in `README.md` for every skill you add or change. To write or review a skill, use `skills/write-a-skill`.
- Frontmatter holds only the spec's fields (`name`, `description`, `license`, `compatibility`, `metadata`, `allowed-tools`). Quote a value that contains `: `.
- A new skill gets a row in the README table and a line in `CHANGELOG.md`. A curated entry gets a link to the skill's own folder and a description you read in its `SKILL.md`.
- Scripts are Python 3.10 or later, standard library only, typed, with `--help` and a test. No network access unless a flag asks for it.
- Keep `version` omitted in `.claude-plugin/plugin.json` and `.claude-plugin/marketplace.json`: Claude Code falls back to the Git commit SHA so every commit on `main` updates installed plugins without manual bumps.
- Never push, open pull requests, change repository settings or post on anyone's behalf without their explicit go-ahead. Prepare the command and the text.
- No secrets, tokens or private data anywhere, including tests: build fake values at runtime.

## Writing style

Plain, active voice, short sentences. Say what a check establishes and no more: never "provably safe", "unhackable" or "trustless".
