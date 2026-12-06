# Matrix B — Spark Open: Baseten vs Fireworks (results, 2026-10-29)

Pulled forward from Oct 30 (full-build deadline moved to Oct 29 21:00 IST).
Raw data: repo `tools/benchmark_matrix_b_report.json`; runner:
`tools/benchmark_matrix_b.py`; every call logged in `partner-usage-log.jsonl`
(purpose `benchmark-matrix-b-sweep`).

## Workload (identical for both providers)

The shipped pipeline's candidate-moment sweep, byte-identical on both
sides: system prompt imported from `spark_open_client.SWEEP_SYSTEM_PROMPT`,
temperature 0.2, `max_tokens` 4000 with the shipped client's one bounded
retry at 8000 on an empty reply, strict-JSON candidate parsing by the
shipped parser. Input: the Holmes full-source Voice Transcribe turns,
regenerated once (the pipeline does not persist its turns) and frozen as
`tools/benchmark_holmes_turns.json` — **104 turns** over the 1026.6s source.
Fixture cost: $0.0513 of Meta credit (ledger $3.2361 → $3.2874); the sweep
calls themselves draw the partner pools, not the Meta ledger.

- Baseten: `meta-models/muse-spark-open-1026` @ inference.baseten.co/v1
- Fireworks: `accounts/fireworks/models/muse-spark-open` @ api.fireworks.ai/inference/v1

## Results (3 reps each, all 6 calls HTTP 200 with parseable strict JSON)

| Metric | Baseten | Fireworks |
|---|---|---|
| Latency, mean (s) | **8.71** (8.60 / 9.65 / 7.88) | 40.94 (29.51 / 48.85 / 44.47) |
| Prompt tokens / call | 4,573 | 4,572 |
| Completion tokens, mean | 2,329 (2,082 / 2,711 / 2,195) | 2,892 (1,979 / 2,902 / 3,796) |
| Total tokens, 3 reps | 20,707 | 22,393 |
| Candidates returned, mean | 10.3 (10 / 12 / 9) | 11.0 (10 / 11 / 12) |
| Top candidate score | 0.96 / 0.96 / 0.96 | 0.96 / 0.95 / 0.96 |
| Empty first reply (needed 8000 retry) | 0 / 3 | 1 / 3 |
| Top-3 overlap vs production picks, mean | 1.33 / 3 (2 / 1 / 1) | 1.67 / 3 (2 / 2 / 1) |

Quality cross-checks:

- **Cross-provider top-3 overlap** (same rep index): 3/3, 2/3, 3/3 —
  the two providers agree with each other as much as **Baseten agrees
  with itself** across reps (rep1 vs rep2: 2/3; rep1 vs rep3: 2/3).
  The sweep is stochastic at temperature 0.2; provider choice is not
  a quality variable at this workload.
- Overlap vs the run-3 production picks is modest for BOTH providers
  (1.33 vs 1.67 of 3) — expected: the benchmark fixture turns were
  regenerated and VT turn segmentation is not bit-deterministic
  (104 turns this time), so the input itself shifted slightly vs the
  run-3 sweep. Not a provider effect.
- Both providers returned the same top score (0.96) on effectively
  every rep; no malformed replies on either side (6/6 parsed by the
  shipped strict parser).

Cost accounting: neither partner pool exposes a per-token deduction in
our usage logs, so consumption is reported in tokens (the Baseten grant
is $100 + up to 2M TPM on this model; the Fireworks grant is $100).
Benchmark consumption: Baseten 20,707 tokens, Fireworks 22,393 tokens —
negligible against either pool.

## Recommendation

- **Primary for judging-week calls: Baseten.** Same model, same output
  quality, ~4.7× faster (8.7s vs 40.9s mean sweep latency), no empty
  first replies in this run, and it is the provider the shipped
  pipeline already uses (partner-verified during judging; the split
  is declared in the README/submission).
- **Fallback: Fireworks.** Fully viable — identical model, clean
  strict-JSON replies, comparable candidates — at ~5× the latency and
  a higher observed empty-reply incidence (1/3 first attempts vs 0/3;
  small n, and the shipped 8000-token retry absorbed it). If Baseten
  is down or rate-limited during judging week, switching the sweep to
  Fireworks costs seconds per run, nothing in quality.
- No code change implied: the shipped pipeline stays on Baseten; this
  matrix is the comparison evidence the Open Weights entry cites.
