---
name: open-problem
description: Turn a rough idea into an open-problem entry for AI verification, with the verification claim that depends on it, a statement at an honest formalization level, known results with sources, and what would count as progress. Use when someone proposes an open problem, conjecture, hardness assumption or research question relevant to verifying AI systems or AI compute, or wants to formalize, sharpen or review an entry on a problem list.
---

# Open problem

Most proposals arrive as one sentence. The hard and valuable part is the formalization, not the write-up. This skill raises a rough idea by one formalization level where it can do so without inventing intent, says what is missing for the next level, and never presents an informal question as a theorem.

Input: the rough statement, or the path to an existing entry to sharpen or review. Add `--auto` to take the proposed defaults instead of asking.

## Formalization levels

| Level | Name | The entry has |
|---|---|---|
| 0 | Idea | A sentence naming the objects and the doubt |
| 1 | Question | Defined objects, the property or quantity asked about, and what a yes, a no and a partial answer would look like |
| 2 | Statement | A mathematical statement: the model of computation or the adversary, the parameters and their ranges, the quantifiers, the precise claim |
| 3 | Formal | A machine-checked statement (Lean 4 or another prover) that type-checks, with the proof left open |

Raising a problem by one level is progress in its own right, and often the main contribution. Credit whoever did it. See [references/formalization-guide.md](references/formalization-guide.md) for the exact level gates, a worked progression, and common failure modes.

## Workflow

1. **Intake.** Read the rough statement, or the entry at the given path. If the target repository already has a problem list, read its README and two of its entries and follow their layout. Otherwise use [assets/problem-template.md](assets/problem-template.md).
2. **Profile.** Before writing, classify the problem:
   - its kinds, one or more of: complexity, cryptography, statistics, learning theory, systems, protocol design, measurement;
   - the verification claim it supports: what a verifier could conclude if the answer is yes, and what stays unknown if it is no;
   - its current level.

   Leave out the template sections that do not apply (below level 3, the formal statement) and say which and why in your hand-over message.
3. **Ask once.** If something only the proposer knows is missing, ask in one round, each question with a proposed default. Usually: the claim it serves, the parameter regime that matters in practice, and how the proposer wants to be credited (default: "the proposer", no name). With `--auto`, take the defaults and list them under Assumptions in the entry. Credit people, not tools: when an agent helped raise the level, add "with AI assistance" after the person who ran it.
4. **Sharpen.** Read [references/formalization-guide.md](references/formalization-guide.md) and raise the level by one where you can without inventing intent. Define each object. Fix the model: who the adversary is, what they control, what the verifier sees and its compute or query budget. Name the parameters and quantifier order. Separate the asymptotic question from the concrete one. When two readings are plausible, state the likelier one under Statement with the reason you chose it, and the other under Variants. If the literal reading has an easy answer, say so and give it, then state the reading that is still open. If any level 2 requirement would require guessing the proposer's intent, stay at level 1 and list the open choices under "Missing for the next level".
5. **Known results.** Search for prior work on the exact question and its nearest neighbors, with public technical terms only: never put unpublished text or names from a private discussion into a search. Every result carries a link to a primary source, with the theorem or section number when you have it. Record how you read it: full text, abstract only, or cited only (seen through someone else's citation, or through a tool's summary of the page). Mark preprints that are not peer reviewed. Log every search (date, where, queries) in the entry, whatever it found: an empty search does not show a problem is open. If prior work already resolves the question or a close variant, say so up front, set `status` to `resolved` or `partially resolved`, or narrow the statement to what remains open; never present a solved question as open.
6. **Progress.** List what would count: a proof, a counterexample, a special case, a reduction to a known assumption, an empirical study, a better bound. Name the cheapest useful first step someone could start this week (a concrete technical check, not "do a literature review").
7. **Formal statement (optional).** When asked for level 3, write the statement in Lean 4 with `sorry` for the proof and check that it compiles: `lake env lean <file>.lean` inside a Lake project, which should report only the `sorry` warning. Record the Lean and mathlib versions from `lean-toolchain` and `lake-manifest.json`. For another prover, run its type-checker and record its toolchain version and exact check command. Sanity-check that the formal statement is not vacuous (for example from `Nat` subtraction truncation or missing hypotheses). A Lean skill such as `lean4` helps with mathlib names and builds. A statement that is not machine-checked stays at level 2.
8. **Self-review.** Before handing over, check that:
   - the statement says what the proposer meant (their original words are quoted at the top of the entry);
   - every known result has a source and says how it was read, and the search log is filled in;
   - the level passes the gate in [references/formalization-guide.md](references/formalization-guide.md), and "Missing for the next level" names the choices still open;
   - no sentence claims difficulty, importance or novelty without a reason;
   - the progress list has a concrete first step someone could start this week.

## Review mode

When reviewing an existing entry:

1. Check the stated `level` against the level gates in [references/formalization-guide.md](references/formalization-guide.md). Downgrade it if a required piece (model, verifier budget, parameters, quantifiers) is missing.
2. Check that the statement matches the quoted original words, or flags where it narrowed or changed them.
3. Check every row in Known results for a primary source, an honest `How read` label, and preprint marking, and check that the search log is filled in.
4. Check that "Why it matters for verification" names a concrete claim and what breaks without it, and that "First step" is actionable.
5. Return the recommended edits as a diff with a one-line reason for each change.

## Output

One Markdown file per problem, named by a short slug (`<slug>.md`), in the problem list's folder or wherever the person says. Quote YAML frontmatter strings that contain `: ` or ` #`. When reviewing an existing entry, give the changes as a diff with a one-line reason for each.

Do not open a pull request, post the entry or send it to a list yourself. Prepare the commit and the command, and let the person run them.
