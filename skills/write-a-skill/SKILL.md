---
name: write-a-skill
description: Write a new agent skill for the OLAV skills repository, or review an existing one, against the repository's bar (the open Agent Skills format, a description that triggers, evidence and human-decides rules, a test on a real case). Use when someone wants to add, draft, improve or review a skill in this repository, or asks how skills here are written.
---

# Write a skill

Input: what the new skill should do, or `review <skill-name>`.

## Before writing

1. **Find a real case:** a task someone in the lab did at least twice, with its inputs and its result. A skill without a case is a guess.
2. **Check it does not exist:** search `skills/` and the curated list in `README.md`. If an outside skill already does the job, propose it for the curated list instead (`CONTRIBUTING.md`).
3. **Name it:** lowercase letters, digits and single hyphens, at most 64 characters, the object or verb a person would type (`open-problem`, `gdoc-mirror`). The folder has the same name.

## Write

Start from [assets/SKILL-template.md](assets/SKILL-template.md).

- **Description**, at most 1,024 characters, in the third person: what the skill does, then "Use when ..." with the words people actually say. Until the skill loads, the agent sees only its name and description, so this line decides whether it ever runs. Quote the value if it contains `: `, ` #`, or starts with a YAML indicator character (`[`, `{`, `&`, `*`, `!`, `%`, `@`, `` ` ``).
- **Frontmatter** holds `name` and `description`, plus `license`, `compatibility`, `metadata` (a flat string-to-string map) or `allowed-tools` if needed. Other fields fail the spec's validator; write arguments and options in the body instead.
- **Body**, under 500 lines: the workflow as numbered steps an agent can follow without guessing. Long detail goes in `references/` (one level deep, no subdirectories), templates in `assets/`, and every file in `references/` or `assets/` must be linked from `SKILL.md`.
- **Scripts (optional):** deterministic steps go in `scripts/`, written in Python 3.10+, standard library only, typed, with `--help`, offline unless a flag asks for network access, and a matching `test_<stem>.py` in `tests/`.
- **Profile first.** A skill that judges or produces work first says what it is looking at, and which of its steps or criteria apply.
- **Ask once.** If it needs input only the person has, it asks in one round, each question with a proposed default.
- **Evidence.** A skill that writes claims ties each one to a source and keeps what was checked apart from what was inferred.
- **A person decides what leaves.** The skill prepares pushes, pull requests, posts, shares and messages. A person runs them.
- **Agent-neutral.** Name tools by what they do, and give a fallback when a step depends on one agent's tool.
- **Clean.** No secrets, tokens, private data or anyone's unpublished work in examples.

## Test

First run the real case in a fresh session without the skill, and note what the agent gets wrong or skips. That is what the skill must fix; a skill that fixes nothing is not needed. Then run it with the skill. Compare its output with what a careful person would have produced, fix the gaps, and run it again. Write down what it produced, with and without the skill, for the pull request.

## Check and submit

1. Run `python3 scripts/validate.py` and `python3 -m unittest discover -s tests`. If curated links changed, also run `python3 scripts/validate.py --check-urls`. If Claude Code is installed, run `claude plugin validate .`.
2. Add a row to the OLAV skills table in `README.md` and a line to `CHANGELOG.md`. If the new skill broadens the plugin's scope, update the description and keywords in `.claude-plugin/plugin.json` and `.claude-plugin/marketplace.json` (leave `version` omitted so every commit on `main` ships).
3. Prepare the branch and the pull request text, including what the skill produced with and without the skill on the real case. The contributor opens the pull request.

## Review mode

For `review <skill-name>`:

1. Read the skill and all files in its folder, and run `python3 scripts/validate.py`.
2. Report against each point under Write, plus repository integration (README table row, CHANGELOG line, `references/` depth and linkage, script rules if `scripts/` exists). For each one, say whether it passes or fails, quoting the line to change.
3. Judge the description: would it trigger on three realistic requests, and stay quiet on three near misses? Name the six requests you used.
4. Check whether the skill fixes a real failure mode that a baseline agent without the skill would get wrong.
