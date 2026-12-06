# VerifiableBench

**An evaluation engine whose scores no model can game — because no
model produces them.** Every VerifiableBench score is computed by a
deterministic, programmatic checker against ground truth that was
created *by construction* when the task was generated. There is no
LLM judge, no rubric vibes, and nothing for a model to sweet-talk.

## The problem

Most LLM benchmarks today fail in one of three ways:

1. **LLM-as-judge circularity.** A model grades a model. Judges have
   known biases (verbosity, formatting, self-preference), can be
   manipulated by the text they are grading, and drift whenever the
   judge model changes — so scores are neither reproducible nor
   auditable.
2. **Static, leaked task sets.** Hand-written benchmarks end up in
   training data. A high score may mean "memorized the test," and
   there is no way to tell.
3. **Unverifiable reporting.** A leaderboard number with no raw
   evidence behind it cannot be replayed, checked, or trusted.

## The approach

VerifiableBench attacks all three:

- **Generated tasks, ground truth by construction.** Tasks are
  produced programmatically from a seeded generator (`tasks.py`).
  The correct answer is computed by the same code that creates the
  task — a filtered record set, an arithmetic result, a function's
  expected behavior — so the ground truth is exact by construction,
  and a fresh, unleaked task set can be regenerated at any time by
  changing the seed.
- **Deterministic checkers, never an LLM judge.** Four task families,
  four kinds of programmatic verification:
  - *Structured extraction* — reply must be strict JSON matching the
    ground-truth record set by exact field equality.
  - *Arithmetic reasoning* — numeric answer extracted and compared
    within tolerance.
  - *Instruction following* — format constraints (line counts,
    required/forbidden elements, ordering, casing, length) checked
    by validators, not by opinion.
  - *Code completion* — the returned function is executed against
    hidden unit tests in a subprocess with a timeout. It passes iff
    the tests pass.
- **Identical-workload cross-provider protocol.** The same model is
  run through the same prompts, temperature, and token budget on two
  independent providers, with repetitions. This separates *model*
  behavior from *serving* behavior: pass rates, latency,
  self-consistency (does the provider agree with itself across
  reps?), and cross-provider agreement (do two independent servings
  of the same weights produce the same answers?).
- **A replayable results receipt.** Every run emits
  `results/receipt.json` with the full raw evidence — prompts,
  replies, latencies, token usage, checker verdicts, and errors —
  plus `results/REPORT.md` with the measured summary. Anyone can
  re-score the receipt offline, because the checkers are code, not
  opinions.

## Prior work: the protocol is already proven

This cross-provider identical-workload method is not a mock-up. On
2026-10-29 we ran it for real on the production candidate-moment
sweep workload of a video-clipping pipeline: the same model (Muse
Spark Open), byte-identical prompts, temperature 0.2, 3 repetitions
per provider, on Baseten vs Fireworks
(`benchmark-matrix-b-results-2026-10-29.md`):

- Mean latency: **8.71s on Baseten vs 40.94s on Fireworks** — same
  model, ~4.7× serving-speed difference.
- Top candidate score: **0.96 on both providers**, on effectively
  every repetition.
- **Cross-provider top-3 agreement (3/3, 2/3, 3/3 across reps) was
  equal to Baseten's agreement with itself** (2/3, 2/3) — provider
  choice was not a quality variable at that workload; the workload's
  stochasticity was.
- All 6 calls returned parseable strict JSON; one Fireworks first
  attempt came back empty (its reasoning consumed the token budget)
  and was absorbed by a bounded retry — a failure mode tonight's
  runner also handles and records.

VerifiableBench generalizes that one-off comparison into a reusable,
task-generating engine.

## Tonight's run (2026-12-06, measured)

Full detail in `results/REPORT.md`; raw evidence in
`results/receipt.json`. 64 calls attempted in total.

- Task set: 16 generated tasks (4 families × 4), seed 20261206,
  2 repetitions per provider, temperature 0.2.
- **Fireworks (Muse Spark Open): 28 of 28 scored calls passed —
  pass rate 1.0 in every family** (extraction, arithmetic,
  instruction, code). Mean latency **3.94s**, mean 716 completion
  tokens per call, 26,676 total tokens on scored calls.
- Verdict-level self-consistency was 14/14 tasks; literal
  extracted-answer identity was 11/14 (0.7857) — and the 3
  differences were all different-but-correct responses (a different
  valid list item; two different correct code implementations).
  That gap is the argument for checker verdicts over string match.
- 4 Fireworks calls (tasks C1 and C2, both reps) returned empty
  replies on both token budgets — the model's reasoning consumed
  the budget before any answer text. A real serving failure mode,
  recorded in the receipt; the same mode appeared once in Matrix B.
- **Baseten route: down at the auth layer.** All 32 calls returned
  HTTP 401 "Authentication required." — and the provider's own
  read-only verification helper, using the same credential pattern,
  returned 401 as well, so the failure sits in the
  account/credential, not in this runner. It is recorded in full in
  the receipt, not hidden. Tonight's cross-provider metrics are
  therefore not computable; the 2026-10-29 Matrix B run above stands
  as the cross-provider evidence for the protocol.

## How to run

```bash
python3 tasks.py            # print the generated task set
python3 run_bench.py        # full run: 16 tasks x 2 providers x 2 reps
python3 run_bench.py --max-tasks 8 --reps 1   # smaller run
```

Outputs land in `results/`: `receipt.json` (raw evidence),
`tasks.json` (task set + ground truths), `REPORT.md` (summary),
`run.log` (progress log). Provider credentials are supplied through
Muse dynamic-credential surrogates (`custom.baseten` /
`custom.fireworks`); no API key is read, printed, or stored by this
code.

## Why the checks can't be shortcut

- The checkers compare against ground truth the model never sees,
  computed independently of the model's reply.
- Code tasks are graded by *executing* the code against hidden
  tests — a plausible-looking function that is wrong fails, exactly
  as it should.
- Extraction is exact field equality; instruction tasks are
  mechanical validators. There is no partial credit for charm.
- The generator's seed produces a fresh task set on demand, so
  memorizing tonight's 16 tasks buys nothing on tomorrow's 16.

## What's proven vs prototype

**Proven:** the generator + checker architecture (all checkers
validated against known-good and known-bad replies before the run);
the cross-provider identical-workload protocol (Matrix B,
2026-10-29, real production workload); the receipt format (tonight's
run, full raw evidence included).

**Prototype:** tonight's 16-task set is a small demonstration
instance — the generator scales to hundreds of tasks per family by
parameter, but difficulty calibration across a large set is future
work. One of tonight's two provider routes (Baseten) was down at the
auth layer, so tonight's cross-provider numbers await a re-run; the
runner records such failures in the receipt instead of papering over
them — which is rather the point of the project.
