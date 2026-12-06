# Innodata AI Hackathon — Coding Task Factory

**Participant:** Kamlesh Thakur (solo) · **Track:** Coding Task Factory
**Target repository:** pallets/click 8.5.1 · **Base commit:** `cf19179e8e2fd54c601378cec9e0d21bb12b6fb1`

An automated factory that turns a real open-source repository into
Harbor-format (v0.25.x) feature-development task packages — with
reference implementations, deterministic verification, and a full
validation matrix. Nothing is handcrafted: a declarative spec registry
drives generation, and every emitted package is proven three ways
before it ships.

## The five generated tasks

Each feature was grep-verified **absent** from click 8.5.1 before it
was admitted (one planned task — deprecated marking — was swapped out
when the check showed click already ships it):

| Task | Feature |
|---|---|
| `command-aliases` | Aliases for `Group` commands in dispatch, help, and completion |
| `duration-type` | `click.Duration` — parses `"1h30m"` into `timedelta` |
| `choice-prefix-matching` | Opt-in unambiguous prefix matching for `Choice` |
| `toml-config-defaults` | `click.toml_config_option` — option defaults from a TOML section |
| `json-schema-export` | `click.to_json_schema` — CLI introspection to JSON Schema |

## Validation — all five tasks pass all three checks

- **nop** (untouched repo + tests): feature tests fail, regression tests pass → reward 0.0
- **oracle** (reference patch applied): **1,821 tests pass, 0 failed** → reward 1.0
- **mutation** (one deliberate break per task): the feature tests catch every break

`harbor lint` (0.25.0): zero findings on all five packages. Harbor
trials themselves need Docker, which the build machine does not have;
the pytest matrix reproduces the reward semantics exactly and the
limitation is documented in
[`task-factory/validation/HARBOR_CHECKS.md`](task-factory/validation/HARBOR_CHECKS.md),
not hidden.

## Layout

- [`task-factory/`](task-factory/) — the factory: `factory.py` (spec
  registry + emitter + validator), `tasks/` (the five generated Harbor
  packages), `validation/` (summary, per-case logs, Harbor checks),
  `README.md`, `TECHNICAL_EXPLANATION.md`
- [`SUBMISSION.md`](SUBMISSION.md) — the submission text, including
  the form-ready Prototype Brief and Technology Stack fields
- [`tasks.py`](tasks.py) / [`run_bench.py`](run_bench.py) /
  [`results/`](results/) — **VerifiableBench**, the methodology core
  (full write-up in [`VERIFIABLEBENCH-README.md`](VERIFIABLEBENCH-README.md)):
  generated evaluation tasks scored by deterministic checkers (no LLM
  judge), run live tonight — Fireworks/Muse Spark Open passed 28/28
  scored calls; the full raw receipt is in `results/receipt.json`
- [`evidence/`](evidence/) — the 2026-10-29 cross-provider benchmark
  (Baseten vs Fireworks, identical workload) the protocol grew from

## Run it

```bash
cd task-factory
python3 factory.py all   # regenerate all five packages + validate
```

Reference implementations and tests were authored with Muse (Kai)
assistance; all tools and models are declared in
[`task-factory/TECHNICAL_EXPLANATION.md`](task-factory/TECHNICAL_EXPLANATION.md).
