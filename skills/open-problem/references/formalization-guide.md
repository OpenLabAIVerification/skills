# Formalization guide

Reference for `open-problem`. Use this to judge whether an entry has earned its level, and to avoid inflating prose into a formal statement.

## Level gates

An entry stays at the highest level whose gate it passes completely.

### Level 0 -> Level 1 (Idea -> Question)

All four must be present:

- **Objects named and scoped:** what system, model, protocol, circuit, hardware or distribution the question is about.
- **Target property or quantity:** the decision property, bound, trade-off or separation being asked about.
- **Verification link:** what a verifier concludes under "yes" and what fails or stays unknown under "no".
- **Answer shapes:** what a yes, a no and a partial answer would look like.

### Level 1 -> Level 2 (Question -> Statement)

Prose decorated with Greek letters is still Level 1. Level 2 requires all five:

- **Model and adversary:** who the adversary is, what they know, what they control (weights, inputs, hardware, randomness, adaptivity), and what is trusted.
- **Verifier view and budget:** what the verifier sees (black-box queries, logits, timings, commitments, traces) and its resource limits (queries, runtime, memory, reference compute).
- **Parameters and domains:** every symbol introduced has a type, range or distribution (asymptotic scaling and concrete regime kept separate).
- **Quantifier order:** exact order of quantifiers (for example, whether the adversary chooses the model before or after seeing the challenge, and whether the guarantee holds worst-case or with high probability over inputs).
- **Precision metric:** exact completeness, soundness, sample complexity, distortion or advantage thresholds.

If setting any of these would invent the proposer's intent, keep the entry at Level 1 and list the open choices under "Missing for the next level".

### Level 2 -> Level 3 (Statement -> Formal)

All three must be present:

- **Type-checked artifact:** compiles cleanly in the target prover with only the open proof obligation (`sorry` in Lean 4) left unproven.
- **Pinned environment:** exact toolchain, library versions and check command recorded.
- **Vacuity sanity check:** verify no accidental truncation (such as `Nat` subtraction), empty domain or contradictory hypothesis makes the statement trivially true or false.

## Worked progression (public example)

**Level 0 (Idea):**
> Can a verifier tell if an inference provider silently quantized a model without re-running the whole forward pass?

**Level 1 (Question):**
Given a reference model $M$ and black-box API access to a provider claiming to serve $M$, can a verifier distinguish $M$ from a lower-precision quantized version $M_q$ using far less compute than one full forward pass of $M$? A "yes" gives a cheap protocol with bounded false-accept and false-reject rates; a "no" shows any distinguisher with fewer than $C$ queries or FLOPs fails against an adaptive provider; a partial answer settles the non-adaptive case or fixes a specific quantization scheme (for example INT4 post-training quantization).

*Missing for Level 2:* what the API returns (sampled tokens, top-$k$ log-probabilities or full logits), whether the provider can adaptively serve $M$ on "test-like" prompts, how close $M_q$ is to $M$ in output distribution, and whether the verifier can precompute reference outputs offline.

**Level 2 (Statement, choosing one explicit reading):**
Fix a reference language model $M$ over vocabulary $V$ with deterministic greedy logits $f_M(x) \in \mathbb{R}^{|V|}$ and a family $\mathcal{Q}_\delta$ of quantized substitutes $M_q$ whose next-token distributions satisfy $\mathbb{E}_{x \sim D}[\mathrm{TV}(P_M(\cdot|x), P_{M_q}(\cdot|x))] \ge \delta$ on a public prompt distribution $D$. A stateless provider commits to either $M$ or some $M_q \in \mathcal{Q}_\delta$ before queries begin; on each prompt $x$, the verifier sees only one sampled token $y \sim P(\cdot|x)$ and has online compute budget $B \ll \mathrm{FLOPs}(M)$ plus $k$ offline reference evaluations of $M$. Does there exist a verifier making $q = O(1/\delta^2)$ queries with completeness $\ge 1 - \varepsilon$ and soundness $\le \varepsilon$ against all $M_q \in \mathcal{Q}_\delta$?

*Variants:* adaptive providers that switch to $M$ on out-of-distribution prompts; providers that return top-$k$ log-probabilities; deterministic decoding with hardware nondeterminism tolerance $\eta$.

## Common failure modes

- **Greek-letter Level 1:** writing $\varepsilon, \delta, n$ without stating the adversary's adaptivity, the verifier's oracle access or the quantifier order.
- **Silent narrowing:** fixing an easy special case (such as a non-adaptive provider) in Statement without recording the choice under Assumptions and Variants.
- **Empty-search openness:** writing "this problem is open" because two web queries returned nothing. Write `open as far as searched` and log the queries.
- **Citation laundering:** stating a theorem from a paper you only saw summarized or cited elsewhere without marking `cited only` or `abstract only`.
- **Unactionable first step:** writing "do a literature review" or "think about lower bounds" instead of a concrete check someone can finish in a week.
