---
name: autoresearch-candidate
description: Turn a rough idea into a candidate for an autoresearch challenge on AI verification (the claim it tests, a one-sentence task, a verifier that checks submissions without trusting them, one honest metric, hardware and budget, gaming risks with their controls, and what the ecosystem keeps), then judge whether it fits a scored challenge or belongs in a research thread. Use when someone proposes, drafts, sharpens or reviews an autoresearch challenge, a verification benchmark or leaderboard, an optimisation or break challenge, or a target for an agent research loop, or wants to reply to a call for challenge proposals.
---

# Autoresearch candidate

An autoresearch challenge tests in the open an empirical claim that AI verification relies on, such as how fast a computation can run on a given chip or how cheap a proof is to check. It fixes a target spec, an automated verifier and one metric, and lets people and coding agents iterate against a shared public baseline. The fields below follow the [call for proposals](https://github.com/ai-verification-observatory/autoresearch/discussions/1), whose TPoW-v1 entry is a complete example.

Most ideas arrive as one sentence. The hard part is the verifier and the gaming analysis, not the write-up. This skill fills each field where it can without inventing intent, says what is still missing, and says plainly when an idea needs a human grader and so belongs in a research thread rather than a challenge.

Input: the rough idea, or the path or text of a proposal to sharpen or review. Add `--auto` to take the proposed defaults instead of asking.

## Two kinds

| Kind | Participants | The verifier | The metric |
|---|---|---|---|
| Optimisation | make a fixed computation faster or smaller | checks outputs against a trusted reference and measures on fixed hardware | throughput, latency, memory or size of the fixed computation |
| Break | attack a scheme with stated parameters, within a budget | confirms the attack works against the unmodified scheme | success rate within the budget, or the budget needed to succeed |

Detection fits either kind: a detector scored on held-out labelled traces is an optimisation challenge, and an evasion that hides work from a fixed detector is a break challenge.

## The five tests

A candidate passes all five, or says what would make it pass.

1. **A program can check it.** The verifier decides correctness without human judgment and without trusting anything the submitter reports. If a person has to grade the result, it is a research question: use `open-problem` instead.
2. **One honest metric.** One number, with a unit and a direction, where improving it is real progress: a faster or smaller computation that still passes the full check, or a stronger attack on the unmodified scheme. It never improves because the check got weaker or the scheme's parameters got looser.
3. **Atomic.** A small, recurring piece reused across systems (a kernel, a proof-system subroutine, a primitive with stated parameters), not a whole system.
4. **Someone relies on it.** It names who uses the result and what they do with it.
5. **Someone can run it.** It fits hardware and a budget that someone could provide.

## Workflow

1. **Intake.** Read the idea or the proposal. Write the candidate from [assets/candidate-template.md](assets/candidate-template.md). If the call it answers uses another format, follow that format in the Proposal section.
2. **Profile.** Before writing, settle:
   - the kind, and the area: compute accounting and treaty verification, verifiable inference, workload detection, hardware assurance, or red teaming;
   - the claim it tests, as one sentence with its numbers where there are any ("workload W does not run faster than X on chip C"), and the scheme, protocol or measurement that depends on it;
   - which of the five tests it already passes.

   Leave out the template sections that do not apply (the loop target, unless a research loop will run it) and say which and why in your hand-over message.
3. **Ask once.** If something only the proposer knows is missing, ask in one round, each question with a proposed default. Usually: the target, meaning the exact computation or scheme with its version and parameters (default: the most specific public description, with every parameter it leaves open listed under Missing before a spec), who relies on the result (default: the scheme's designers and anyone who cites its numbers), the hardware they can reach (default: one current datacenter GPU, budget unknown), whether they would help build it (default: "would review the spec"), and how to credit them (default: "the proposer", no name; when the idea comes from the call's own list, credit the call). With `--auto`, take the defaults and list them under Assumptions.
4. **Sharpen the fields,** in this order, since each depends on the one before:
   - **Problem.** The claim, why it matters, and what goes wrong for verification if it is false.
   - **Target.** The frozen computation or scheme, with its version and parameters. For a break, the threat model: what the attacker controls, what it sees, and what it may not use.
   - **Task.** One sentence: the inputs a submission receives and the output it returns.
   - **Verifier.** What it recomputes or checks, against which reference, and what it trusts. Say how strong the check is: every output recomputed (exact), or k units sampled after the outputs are fixed (statistical). For sampling, give the formula: a submission with a fraction f of wrong units passes with probability at most (1 - f)^k, so k = 1,000 checks catch f = 0.5% with probability about 0.993, and f = 0.1% only with about 0.63. For a break challenge, the verifier runs the unmodified scheme on what the attack produced. A budget the attack could exceed while it runs (memory, queries, time) is enforced by the harness during the run, not checked afterwards.
   - **Metric.** The number, its unit and direction, how it is measured (for example the median of five timed trials), the baseline with its exact conditions and source, and why improving it is real progress. For a break, the baseline is the best known attack, or the trivial one; with no measured attack, give an estimate with its formula and label it. If the idea has two numbers, fix one as a bound and score the other, or split it into two candidates. If the metric could rise by computing less, checking less or drawing easier inputs, change the metric or the verifier before going on.
   - **Hardware and budget.** For each leaderboard: the exact hardware, pinned software versions, wall-clock per run, runs allowed per submission, and an estimated cost (runs × hours per run × price per hour), marked as an estimate, with the price taken from a named public price list and its date, or labelled as an assumption.
   - **Gaming risks.** Go through [references/gaming-risks.md](references/gaming-risks.md). Keep the risks that apply. For each, give the control and the test that shows the control holds: a tamper test or negative control that the harness must fail.
   - **Output.** What stays when the challenge ends (a public bound with its conditions, a library, a finding, a break) and who uses it for what.
   - **References.** Primary sources, each with a link. Search with public technical terms only: never put unpublished text or names from a private discussion into a search. Record how each source was read: full text, abstract only, or cited only (through someone else's citation, a search result or a tool's summary of the page) and log every search, whatever it found.
   - **You.** What the proposer will do.
5. **Verdict.** One of:
   - *candidate*: passes the five tests;
   - *candidate after changes*: each test that fails or only partly passes has a change in reach that would make it pass; list the changes;
   - *research thread*: fails test 1; hand the idea to `open-problem`;
   - *not yet*: fails test 4 or 5 and nothing in reach fixes it.

   Give one sentence of reason for each test that does not fully pass.
6. **Loop target (optional).** Only when the person says an agent research loop will run against it (`--auto` skips this step), fill the loop section: the repository and commit, the one file the agent may edit, the baseline command and its metric, the checks that must pass after every kept change, wall-clock per run and runs per session, and who reviews what the loop finds.
7. **Self-review.** Before handing over, check that:
   - the proposer's original words are quoted at the top;
   - the verifier trusts nothing the submitter controls: outputs, timings, inputs, environment;
   - no field claims more than the verifier establishes. A leaderboard holds the best public result under stated conditions: it shows what is achievable and proves nothing about what is not;
   - every number carries its unit, its formula and its conditions, and every baseline has a source;
   - every gaming risk kept has a control and a test;
   - the Proposal section reads on its own, without the Assessment, and stays short: one paragraph per field, with long detail moved to the Assessment. A call for proposals wants a clear problem more than a finished spec.

## Output

One Markdown file per candidate, named by a short slug (`<slug>.md`). The Proposal section is the reply to a call for proposals; the Assessment below it is for the proposer and the reviewers. When reviewing an existing proposal, give the verdict, then the changes as a list with one line of reason each.

Do not post the proposal, open an issue or pull request, or start a run yourself. Prepare the text and the command, and let the person run them.
