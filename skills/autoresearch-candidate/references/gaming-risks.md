# Gaming risks

A gaming risk is any way to raise the score without the progress the metric stands for. For each risk that applies, the candidate names a control and a test: a tamper test or negative control that the harness must fail, run whenever the harness changes. A control without a test is a hope. Where the last column says "review", no automated test fits and a maintainer checks the harness code instead.

## Contents

- [Inputs](#inputs)
- [Correctness](#correctness)
- [Measurement](#measurement)
- [Environment](#environment)
- [Scope](#scope)
- [Break challenges](#break-challenges)
- [Process](#process)

## Inputs

| Risk | Looks like | Control | Test that shows the control holds |
|---|---|---|---|
| Precomputation | Outputs computed in advance for inputs that can be guessed | Draw inputs when the run starts, from fresh public randomness (a beacon such as drand) mixed with a private nonce the harness reveals afterwards | A submission that returns stored outputs for an earlier seed fails on a fresh one |
| Overfitting to known inputs | Tuning to the published test set | Fresh inputs for every scored run; the public set is for development only | Score the same submission on the public set and on fresh inputs; a gap larger than run-to-run noise is flagged |
| Easy inputs | Doing well only on the inputs the harness happens to draw | Fix the input distribution in the spec and sample it in the harness | Review: the sampler matches the spec |
| Label leakage (detection) | Features that reveal the label but not the work: file names, trace length, timestamps | Produce declared and hidden traces with the same pipeline and strip metadata | A classifier on metadata alone scores at chance |

## Correctness

| Risk | Looks like | Control | Test that shows the control holds |
|---|---|---|---|
| Skipped work | Plausible outputs without doing the computation | Recompute against a trusted reference: every output, or k units sampled after the outputs are fixed. A fraction f of wrong units passes k samples with probability at most (1 - f)^k | A submission with one wrong unit fails when every output is checked; when sampling, one with a fraction f wrong fails at the expected rate over many runs |
| Approximate work | A cheaper computation that differs in a few bits | Bit-exact comparison, or a tolerance the spec justifies from the claim | Flip one low-order bit of one output: the run fails |
| Predicted sample | Only the units the verifier will check are right | Fix the outputs first (written out or hashed), then draw the sample from randomness the submission never sees | Review: the sample seed is drawn after the outputs are fixed |
| Loose bound | A time bound or baseline set from a slow honest implementation, so any attack or kernel beats it | Set bounds from the fastest public honest implementation, or from a companion optimisation track | Review: the bound cites the implementation and the run it came from |
| Trusted reference is wrong | The reference itself has a bug that a submission matches | Two independent reference implementations agree on a test set before launch | Review: the agreement run is logged |

## Measurement

| Risk | Looks like | Control | Test that shows the control holds |
|---|---|---|---|
| Self-reported timing | The submission reports its own time, or starts the clock late | The harness times from releasing the inputs to receiving the last output | A submission that sleeps before reporting scores worse |
| Lucky trials | Rerunning until one trial is fast | Median of N trials per submission, N fixed in the spec; a limit on submissions per period | Run the baseline N times and publish the spread: a gain inside the spread is not a gain |
| Thermal and clock state | A cold chip or boosted clocks | Warm-up runs, a thermal gate before timing, fixed clocks where the platform allows | Temperature and clocks are logged per trial; a trial outside the gate is rejected |
| Hardware variance | One unit of the same chip model runs faster | One machine per leaderboard, or a baseline rerun on the same machine before each batch | The baseline rerun stays inside its published spread |

## Environment

| Risk | Looks like | Control | Test that shows the control holds |
|---|---|---|---|
| Offloading | Work done on the host CPU, another device or over the network | A sandbox with no network, pinned devices, CPU and process limits; a separate track when host help is part of the question | A submission that opens a socket, spawns extra processes or touches another device fails |
| Harness tampering | The submission edits the harness, the reference or the clock | The harness runs outside the submission's sandbox, read-only, with its hash logged on every run | A submission that writes to the harness path fails |
| Leaked secrets | The private nonce or the sample seed reaches the submission | Secrets live only in the harness process and are revealed after the run | A submission that reads the harness's environment or memory finds nothing it can use; review the isolation |

## Scope

The claim gets weaker when the score rises because the task changed.

| Risk | Looks like | Control | Test that shows the control holds |
|---|---|---|---|
| Changed workload | Fewer layers, smaller sizes, another data type, a different seed derivation | A frozen, versioned spec; the verifier checks against the frozen reference | A submission that computes a smaller variant fails |
| Changed metric | Counting operations the task does not need | The harness computes the metric from the spec, never from what the submission reports | Review: the metric reads only harness measurements |
| Reduced parameters (break) | The attack works only against weaker parameters | Parameters fixed in the spec; an attack on reduced parameters is reported as such, on its own track | The verifier runs the scheme at the stated parameters |

## Break challenges

In a break, doing less work is the attack, so the risks under Correctness that concern skipped or approximate work turn around: the verifier's job is to confirm the outcome against the unmodified scheme and to hold the attack to its budget.

| Risk | Looks like | Control | Test that shows the control holds |
|---|---|---|---|
| Wrong target | The attack breaks a reimplementation or a variant, not the scheme | The verifier runs the unmodified reference implementation on what the attack produced | Review: the verifier imports the pinned reference |
| Budget overrun | Success with more compute, queries or time than stated | The harness meters the budget, or reproduces the attack within it | An attack given one query too few fails |
| Memory budget | The attack keeps more data than the budget allows, which no check after the run can see | The harness enforces the budget during the run: it allocates and holds the memory the attack may not use, or caps it with the platform's limits | The honest reference fails when given slightly less memory than it needs |
| Scheme rejects honest provers | The scheme fails honest provers under normal noise, so a break measures noise | Calibrate before launch: the unmodified honest prover passes at the stated parameters | The honest prover passes with its full budget and fails with a small cut, so the check is both fair and sensitive |
| Lucky success | One success out of many attempts | Success rate over N fresh instances, N fixed before the run | Review: the score counts every one of the N instances, failures included |
| Out-of-model access | Information the threat model denies the attacker: the verifier's randomness, physical access, a debug interface | The threat model is written into the spec, and the harness exposes only what it allows | Review: the harness interface matches the threat model |

## Process

| Risk | Looks like | Control | Test that shows the control holds |
|---|---|---|---|
| Many identities | Splitting submissions across accounts to get more trials | Submission limits per team, and trials counted per submission | Review: limits are enforced in the submission system |
| Copying | Resubmitting someone else's code | Public submissions with timestamps and licences; credit goes to the first verified submission | Review: the leaderboard stores the commit and the time |
| Results without conditions | A number quoted without hardware, versions or date | Every leaderboard entry stores the commit, an environment hash and the conditions | Review: each entry reproduces from what it stores |
