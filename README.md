# OLAV skills

[![check](https://github.com/ai-verification-observatory/skills/actions/workflows/check.yml/badge.svg)](https://github.com/ai-verification-observatory/skills/actions/workflows/check.yml)

A curated list of skills of the Open Lab for AI Verification.

These are agent skills for people who check what AI systems and AI compute actually did. They cover stating open problems precisely, proposing scored challenges, keeping shared documents reviewable and running research with the evidence attached. Each skill is a folder with a `SKILL.md` in the open [Agent Skills](https://agentskills.io/specification) format, so the same files work in Claude Code, Codex and the other agents that read it.

The repository holds two things:

- **OLAV skills**, in [`skills/`](skills/): written here, held to the bar below, tried on real work of the lab.
- **Curated skills**: outside skills we use for verification work, each one read at its source.

## Install

**Claude Code**, as a plugin:

```bash
claude plugin marketplace add ai-verification-observatory/skills
claude plugin install olav-skills@olav
```

Every commit on `main` is a release. Update the marketplace and the installed plugin, then restart Claude Code:

```bash
claude plugin marketplace update olav
claude plugin update olav-skills@olav
```

**Codex, Cursor, OpenCode and other agents**, with [skills.sh](https://github.com/vercel-labs/skills):

```bash
npx skills add ai-verification-observatory/skills
```

Add `--skill open-problem` for one skill or `-a codex` for one agent. This copies the files, so run it again to update.

**By hand:** copy or link a folder from `skills/` into your agent's skills directory, for example `~/.claude/skills/` for Claude Code or `~/.agents/skills/` for Codex.

## OLAV skills

| Skill | What it does | Use when |
|---|---|---|
| [open-problem](skills/open-problem/SKILL.md) | Turns a rough idea into a problem entry: the verification claim that depends on it, the statement at an honest formalization level, known results with sources, and what counts as progress | You have a sentence or two about a problem that matters for AI verification and want it on a problem list |
| [autoresearch-candidate](skills/autoresearch-candidate/SKILL.md) | Turns an idea into a challenge proposal: the claim it tests, a verifier that trusts nothing the submitter reports, one honest metric, hardware and budget, and gaming risks with their controls, then says whether it fits a challenge | You want to propose or review an autoresearch challenge, a verification benchmark or a target for an agent research loop |
| [gdoc-mirror](skills/gdoc-mirror/SKILL.md) | Pulls a Google Doc into Markdown in a repository, comments kept when the tool allows, with provenance and a reviewable diff | A document is edited and commented in Google Docs, and its state should live on GitHub |
| [gdoc-sidemark](skills/gdoc-sidemark/SKILL.md) | Shows a Google Doc and its comments in VS Code, then sends replies, resolutions and comments back, and edits as suggestions | You want to edit or answer comments in VS Code while co-authors stay in Google Docs |
| [write-a-skill](skills/write-a-skill/SKILL.md) | Writes a skill for this repository, or reviews one, against the bar below | You want to add a skill here or check one before a pull request |

## Curated skills

Outside skills we reach for in verification work. Each link and description was checked against its repository on 2026-12-15. Licenses vary: read the source repository's license before you copy a skill.

### Formal methods

- [lean4](https://github.com/cameronfreer/lean4-skills/tree/main/plugins/lean4/skills/lean4): Lean 4 theorem proving. Edits `.lean` files, debugs builds, searches mathlib, formalizes mathematics and looks for counterexamples. Pairs with `open-problem` when a statement moves into Lean.

### Security and audits

- [constant-time-analysis](https://github.com/trailofbits/skills/tree/main/plugins/constant-time-analysis/skills/constant-time-analysis) (Trail of Bits): finds timing side channels in cryptographic code.
- [differential-review](https://github.com/trailofbits/skills/tree/main/plugins/differential-review/skills/differential-review) (Trail of Bits): security review of a diff, with blast radius and test coverage of the changed code.
- [fp-check](https://github.com/trailofbits/skills/tree/main/plugins/fp-check/skills/fp-check) (Trail of Bits): takes one suspected vulnerability to a true or false positive verdict, with the evidence.
- [mutation-testing](https://github.com/trailofbits/skills/tree/main/plugins/mutation-testing/skills/mutation-testing) (Trail of Bits): runs mutation campaigns and investigates the mutants that survive.
- [security-audit](https://github.com/cloudflare/security-audit-skill/tree/main/skills/security-audit) (Cloudflare): multi-phase security audits with independently verified findings.

### Research and papers

- [research](https://github.com/mattpocock/skills/tree/main/skills/engineering/research) (Matt Pocock): investigates a question against primary sources and writes the findings to a Markdown file.
- [deep-research](https://github.com/Imbad0202/academic-research-skills/tree/main/deep-research): literature reviews, systematic reviews and fact checks through a multi-agent pipeline.
- [academic-paper-reviewer](https://github.com/Imbad0202/academic-research-skills/tree/main/academic-paper-reviewer): simulated peer review from several reviewer roles, including a devil's advocate.
- [pdf](https://github.com/anthropics/skills/tree/main/skills/pdf) (Anthropic): reads PDFs and extracts their text and tables.

### Engineering discipline

- [systematic-debugging](https://github.com/obra/superpowers/tree/main/skills/systematic-debugging) (Superpowers): finds the root cause of a bug or failing test before proposing a fix.
- [verification-before-completion](https://github.com/obra/superpowers/tree/main/skills/verification-before-completion) (Superpowers): runs the check and reads its output before claiming that anything works.
- [tdd](https://github.com/mattpocock/skills/tree/main/skills/engineering/tdd) (Matt Pocock): red, green, refactor.
- [grilling](https://github.com/mattpocock/skills/tree/main/skills/productivity/grilling) (Matt Pocock): stress-tests a plan, design or idea by questioning it.

### Writing skills

- [skill-creator](https://github.com/anthropics/skills/tree/main/skills/skill-creator) (Anthropic): creates and improves skills, runs evals and tunes descriptions so they trigger.
- [writing-skills](https://github.com/obra/superpowers/tree/main/skills/writing-skills) (Superpowers): creates skills and tests them before use.

## The bar

Every OLAV skill meets these, and `write-a-skill` reviews against them.

1. **Format.** Open Agent Skills format: `name` and `description` only (plus the spec's optional fields), `name` equal to the folder. `python3 scripts/validate.py` passes.
2. **Trigger.** The description says what the skill does, then "Use when ..." in the words people actually type.
3. **Small.** `SKILL.md` stays under 500 lines. Detail goes in `references/` (one level deep), templates in `assets/`, deterministic steps in `scripts/` with a test.
4. **Evidence.** A skill that produces claims ties each one to a source and keeps what was checked apart from what was inferred.
5. **A person decides what leaves.** Skills prepare pushes, pull requests, posts, shares and messages. A person runs them.
6. **Tried on real work.** The pull request says what the skill produced on a real case.
7. **Agent-neutral.** Tools are named by what they do, with a fallback when a step depends on one agent's tool.
8. **Clean.** No secrets, no private data and no one's unpublished work in examples.

## Contributing

Add an OLAV skill, improve one, or propose an outside skill for the curated list: see [CONTRIBUTING.md](CONTRIBUTING.md). Agents working in this repository read [AGENTS.md](AGENTS.md). To report a vulnerability, secret leak or prompt-injection bug, see [SECURITY.md](SECURITY.md).

## License

[Apache-2.0](LICENSE). Curated skills keep their own licenses.
