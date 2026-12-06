# VerifiableBench — measured results

Run: 2026-12-06T14:35:54.136346+00:00 → 2026-12-06T14:39:05.656014+00:00  
Tasks: 16 generated tasks (['A1', 'A2', 'A3', 'A4', 'B1', 'B2', 'B3', 'B4', 'C1', 'C2', 'C3', 'C4', 'D1', 'D2', 'D3', 'D4']), seed 20261206, ground truth by construction. Model: Muse Spark Open on both providers. Temperature 0.2, max_tokens 1200 (one retry at 1500 on an empty reply). Repetitions per provider per task: 2. Scoring: deterministic programmatic checkers only — no LLM judge.

## Headline numbers

| Metric | Baseten | Fireworks |
|---|---|---|
| Calls made | 32 | 32 |
| Call errors | 32 | 4 |
| Pass rate (of scored calls) | n/a | 1.0 |
| Passes | 0/0 | 28/28 |
| Mean latency (s) | n/a | 3.94 |
| Mean completion tokens | n/a | 716 |
| Total tokens (scored calls) | 0 | 26676 |
| Self-consistency (rep agreement, n=0/14) | n/a | 0.7857 |

## Cross-provider agreement (same task, same rep)

- Identical extracted answer: n/a (n=0 task-rep pairs)
- Same pass/fail verdict: n/a (n=0 task-rep pairs)

## Pass rate by task family

| Family | Baseten | Fireworks |
|---|---|---|
| arithmetic | n/a | 1.0 |
| code | n/a | 1.0 |
| extraction | n/a | 1.0 |
| instruction | n/a | 1.0 |

## Failures

- A1 / baseten / rep 1: HTTP 401: {"error":"Authentication required."}
- A1 / baseten / rep 2: HTTP 401: {"error":"Authentication required."}
- A2 / baseten / rep 1: HTTP 401: {"error":"Authentication required."}
- A2 / baseten / rep 2: HTTP 401: {"error":"Authentication required."}
- A3 / baseten / rep 1: HTTP 401: {"error":"Authentication required."}
- A3 / baseten / rep 2: HTTP 401: {"error":"Authentication required."}
- A4 / baseten / rep 1: HTTP 401: {"error":"Authentication required."}
- A4 / baseten / rep 2: HTTP 401: {"error":"Authentication required."}
- B1 / baseten / rep 1: HTTP 401: {"error":"Authentication required."}
- B1 / baseten / rep 2: HTTP 401: {"error":"Authentication required."}
- B2 / baseten / rep 1: HTTP 401: {"error":"Authentication required."}
- B2 / baseten / rep 2: HTTP 401: {"error":"Authentication required."}
- B3 / baseten / rep 1: HTTP 401: {"error":"Authentication required."}
- B3 / baseten / rep 2: HTTP 401: {"error":"Authentication required."}
- B4 / baseten / rep 1: HTTP 401: {"error":"Authentication required."}
- B4 / baseten / rep 2: HTTP 401: {"error":"Authentication required."}
- C1 / baseten / rep 1: HTTP 401: {"error":"Authentication required."}
- C1 / baseten / rep 2: HTTP 401: {"error":"Authentication required."}
- C1 / fireworks / rep 1: empty reply on both attempts
- C1 / fireworks / rep 2: empty reply on both attempts
- C2 / baseten / rep 1: HTTP 401: {"error":"Authentication required."}
- C2 / baseten / rep 2: HTTP 401: {"error":"Authentication required."}
- C2 / fireworks / rep 1: empty reply on both attempts
- C2 / fireworks / rep 2: empty reply on both attempts
- C3 / baseten / rep 1: HTTP 401: {"error":"Authentication required."}
- C3 / baseten / rep 2: HTTP 401: {"error":"Authentication required."}
- C4 / baseten / rep 1: HTTP 401: {"error":"Authentication required."}
- C4 / baseten / rep 2: HTTP 401: {"error":"Authentication required."}
- D1 / baseten / rep 1: HTTP 401: {"error":"Authentication required."}
- D1 / baseten / rep 2: HTTP 401: {"error":"Authentication required."}
- D2 / baseten / rep 1: HTTP 401: {"error":"Authentication required."}
- D2 / baseten / rep 2: HTTP 401: {"error":"Authentication required."}
- D3 / baseten / rep 1: HTTP 401: {"error":"Authentication required."}
- D3 / baseten / rep 2: HTTP 401: {"error":"Authentication required."}
- D4 / baseten / rep 1: HTTP 401: {"error":"Authentication required."}
- D4 / baseten / rep 2: HTTP 401: {"error":"Authentication required."}

Full raw evidence (prompts, replies, latencies, token usage, checker verdicts): `receipt.json`. Task set with ground truths: `tasks.json`.

## Notes (hand-written addendum to the generated report)

- **Baseten was down at the auth layer, not beaten.** All 32 Baseten
  calls returned HTTP 401 "Authentication required." — and the
  provider's own read-only verification helper (`baseten_api.py
  models`, same credential pattern) returned 401 too, so the failure
  is in the account/credential, not in this runner. Cross-provider
  metrics are therefore not computable tonight (n=0 pairs); the
  2026-10-29 Matrix B run is the cross-provider evidence.
- **Fireworks: 28 of 28 scored calls passed (pass rate 1.0)** across
  all four families, mean latency 3.94s, mean 716 completion tokens,
  26,676 total tokens on scored calls.
- **The 4 Fireworks errors are a real serving finding, not a scoring
  artifact:** on tasks C1 and C2 (both reps), the model returned an
  empty reply on both the 1200- and 1500-token budgets — its internal
  reasoning consumed the entire budget before any answer text. C4
  needed the retry on both reps and then passed. This is the same
  empty-reply failure mode observed once on Fireworks in the
  2026-10-29 Matrix B run.
- **Self-consistency, read carefully:** verdict-level agreement
  across reps was 14/14 (every scored task passed on both reps).
  Literal extracted-answer identity was 11/14 (0.7857). The 3
  differences were all *different but correct* responses — a
  different valid fruit in the C3 list, and two different correct
  implementations in D2/D3. This is exactly why VerifiableBench
  scores by checker verdict rather than string match: string identity
  would have marked correct answers as inconsistent.
- Ground-truth families (extraction A1–A4, arithmetic B1–B4) agreed
  on the extracted answer on 8/8 task pairs.
