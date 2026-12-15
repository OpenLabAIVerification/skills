---
title: <challenge name>
slug: <slug>
kind: <optimisation | break>
area: <compute accounting and treaty verification | verifiable inference | workload detection | hardware assurance | red teaming>
verdict: <candidate | candidate after changes | research thread | not yet>
proposed_by: <name or handle, as the proposer wants to be credited>
updated: <YYYY-MM-DD>
---

# <Challenge name>

> <The proposer's original words, unedited.>

## Proposal

### <Challenge name>

**Problem.** <The verification claim or assumption it tests, with its numbers, and why it matters.>

**Target.** <The frozen computation or scheme, with its version and parameters. For a break, the threat model: what the attacker controls, sees and may not use.>

**Task.** <What a submission does, in one sentence.>

**Verifier.** <How a program checks that a submission is correct, what it trusts, and whether it checks every output or a sample.>

**Metric.** <One number, its unit and direction, how it is measured, the baseline with its conditions, and why improving it is real progress.>

**Hardware and budget.** <What it runs on, per leaderboard, and the estimated cost.>

**Gaming risks.** <How someone could raise the score without real progress, and how to stop it.>

**Output.** <What the ecosystem keeps, and who uses it.>

**References.** <Papers, code, prior benchmarks.>

**You.** <Whether you would help build it.>

## Assessment

### The five tests

| Test | Pass | Why, or what would make it pass |
|---|---|---|
| A program can check it | <yes, no, partly> | |
| One honest metric | | |
| Atomic | | |
| Someone relies on it | | |
| Someone can run it | | |

### Gaming controls

| Risk | Control | Test that shows the control holds |
|---|---|---|
| <risk> | <control> | <tamper test or negative control the harness must fail> |

### Assumptions

<Defaults taken for anything the proposer did not specify.>

### Missing before a spec

<The choices only the proposer, a maintainer or a specialist can make before the spec and the verifier can be written.>

### Sources

| Source | What it supports | How read |
|---|---|---|
| <link, with section or table; note preprints> | <the field or number it backs> | <full text, abstract only, or cited only> |

Searched: <date, where, and the queries, whatever they found>

## Loop target

<Only when an agent research loop will run against this challenge; delete otherwise.>

| Item | Value |
|---|---|
| Repository and commit | |
| File the agent may edit | |
| Baseline command and metric | |
| Checks that must pass after every kept change | |
| Wall-clock per run, runs per session, hardware | |
| Who reviews what the loop finds | |
