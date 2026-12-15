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

- **Description**, at most 1,024 characters, in the third person: what the skill does, then "Use when ..." with the words people actually say. Until the skill loads, the agent sees only its name and description, so this line decides whether it ever runs. Quote the value if it contains `: `.
- **Frontmatter** holds `name` and `description`, plus `license`, `compatibility`, `metadata` or `allowed-tools` if needed. Other fields fail the spec's validator; write arguments and options in the body instead.
- **Body**, under 500 lines: the workflow as numbered steps an agent can follow without guessing. Long detail goes in `references/` (one level deep, each file linked from `SKILL.md`), templates in `assets/`, and deterministic steps in `scripts/` with a test in `tests/`.
- **Profile first.** A skill that judges or produces work first says what it is looking at, and which of its steps or criteria apply.
- **Ask once.** If it needs input only the person has, it asks in one round, each question with a proposed default.
- **Evidence.** A skill that writes claims ties each one to a source and keeps what was checked apart from what was inferred.
- **A person decides what leaves.** The skill prepares pushes, pull requests, posts, shares and messages. A person runs them.
- **Agent-neutral.** Name tools by what they do, and give a fallback when a step depends on one agent's tool.
- **Clean.** No secrets, tokens, private data or anyone's unpublished work in examples.

## Test

First run the real case in a fresh session without the skill, and note what the agent gets wrong or skips. That is what the skill must fix; a skill that fixes nothing is not needed. Then run it with the skill. Compare its output with what a careful person would have produced, fix the gaps, and run it again. Write down what it produced, with and without the skill, for the pull request.

## Check and submit

1. `python3 scripts/validate.py` and `python3 -m unittest discover -s tests` pass.
2. Add a row to the OLAV skills table in `README.md` and a line to `CHANGELOG.md`.
3. Prepare the branch and the pull request text, including what the skill produced on the real case. The contributor opens the pull request.

## Review mode

For `review <skill-name>`: read the skill, run the validator, then report against each point under Write. For each one, say whether it passes or fails, quoting the line to change. Then judge the description: would it trigger on three realistic requests, and stay quiet on three near misses? Name the six requests you used.
