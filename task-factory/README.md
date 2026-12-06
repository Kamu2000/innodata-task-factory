# Coding Task Factory — pallets/click

An automated task factory for the Innodata AI Hackathon (Track 1:
Coding Task Factory). The factory reads the **pallets/click**
repository at a pinned base commit and produces **Harbor-format
feature-development task packages** — no handcrafted tasks: every
package in `tasks/` is emitted by `factory.py` from a declarative
task-spec registry, and every package is validated by the factory's
own nop / oracle / mutation matrix before it is accepted.

## The five generated tasks

All target click **8.5.1** (`cf19179e8e2fd54c601378cec9e0d21bb12b6fb1`).
Each feature was verified absent from the upstream source by grep
before it was chosen (see TECHNICAL_EXPLANATION.md for the swap this
caused). The tasks are feature-development tasks, not bug fixes:

| task | feature | fail_to_pass | pass_to_pass |
|---|---|---:|---:|
| `command-aliases` | Aliases for `Group` commands: dispatch, help listing, completion | 13 | 178 |
| `duration-type` | `click.Duration` type parsing `"1h30m"` → `timedelta` | 27 | 68 |
| `choice-prefix-matching` | Opt-in unambiguous prefix matching for `Choice` | 10 | 744 |
| `toml-config-defaults` | `click.toml_config_option`: option defaults from a TOML file | 11 | 722 |
| `json-schema-export` | `click.to_json_schema`: CLI structure → JSON Schema | 10 | 39 |

Each package (`tasks/<slug>/`) contains:

- `instruction.md` — the complete requirements; the only file the
  evaluated AI sees.
- `solution/solution.patch` + `solution/solve.sh` — the reference
  implementation as a patch against the base commit.
- `tests/` — the new feature tests, `fail_to_pass.json` /
  `pass_to_pass.json` (SWE-bench-style test ID lists), and `test.sh`,
  the verifier (reward 1.0 iff every listed test passes, else 0.0).
- `environment/Dockerfile` — builds click at the base commit.
- `task.toml` — Harbor metadata incl. repository, full base commit,
  and license (BSD-3-Clause).

## Setup

Requirements: Python 3.12, a pristine clone of pallets/click at the
base commit, and a venv with click's test dependencies (pytest).

```bash
git clone https://github.com/pallets/click ~/workspace/innodata-click
git -C ~/workspace/innodata-click checkout cf19179e8e2fd54c601378cec9e0d21bb12b6fb1
# venv used for collection/validation (defaults shown):
#   CLICK_BASELINE_REPO=~/workspace/innodata-click
#   CLICK_VENV_PYTHON=/tmp/click-venv/bin/python
```

## Run

```bash
python3 factory.py build      # emit all 5 packages into tasks/
python3 factory.py validate   # run the validation matrix -> validation/
python3 factory.py all        # both
```

`build` is deterministic and re-runnable from a clean checkout: it
re-emits every package from `assets/` (instruction texts, patches,
feature tests) and re-collects the `fail_to_pass` / `pass_to_pass`
test IDs from the baseline suite with `pytest --collect-only`.

`validate` reproduces the Harbor reward semantics locally with
pytest (this machine has no Docker):

- **nop** — baseline + feature tests: feature tests fail, regression
  tests pass (reward would be 0.0).
- **oracle** — baseline + reference patch + all tests: everything
  passes (reward would be 1.0).
- **mutation** — oracle + one deliberate break in the reference
  implementation: at least one feature test must fail, proving the
  tests detect broken implementations.

Results land in `validation/SUMMARY.md` with per-case logs.
Current result: **all 5 tasks PASS all three checks** (71 feature
tests, 2,251 regression test IDs; oracle runs pass 1,821 tests with
0 failures — see the summary for per-task numbers).

Static Harbor validation (Harbor 0.25.0): `harbor lint` reports
**zero findings** on all five packages. `harbor check` and trial
execution need Docker and could not run here — see
`validation/HARBOR_CHECKS.md` for exactly what ran and what didn't.

## Architecture

```
factory.py            the pipeline: spec registry + emitter + validator
assets/
  instructions/       one instruction.md source per task
  patches/            reference solution patches (vs the base commit)
  tests/              feature test files
  mutations/          one deliberate-break patch per task
tasks/                generated Harbor packages (factory output)
validation/           SUMMARY.md, per-case pytest logs, Harbor notes
```

A task spec (`TaskSpec` in `factory.py`) declaratively binds: slug,
title, difficulty, the instruction file, the solution patch, the
feature test file, the **regression selection** (the existing click
test files most related to the touched modules — their collected IDs
become `pass_to_pass.json`), and the mutation patch + description.
Adding a task = adding assets + one registry entry; the emitter and
validator are generic.

Methodology note: the factory's discipline — identical workloads,
frozen fixtures, deterministic checkers, replayable evidence — is the
same one used by the VerifiableBench prototype in the parent folder
(`../`), which remains the methodology core of the submission.
