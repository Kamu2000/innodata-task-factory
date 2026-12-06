# Technical explanation

## What was built

A task factory (`factory.py`) that turns declarative task specs into
Harbor-format feature-development task packages for pallets/click
8.5.1 (base commit `cf19179e8e2fd54c601378cec9e0d21bb12b6fb1`), plus a
local validation harness that proves each package's reward semantics
without Docker.

## Feature selection and the one swap

Candidate features were verified **absent** from the 8.5.1 source by
grep before any building:

- `aliases` — no matches in `src/click/` → command aliases are new.
- `timedelta` / `class Duration` — no matches → `Duration` type is new.
- `toml` — no matches → TOML config defaults are new.
- `json_schema` / JSON Schema — no matches → schema export is new.
- `prefix` in `types.py` — no matches → `Choice` prefix matching is new.
- **`deprecated` — PRESENT upstream.** Click 8.5.1 already ships
  `deprecated=` for commands and options (`core.py`:
  `_format_deprecated_label`, `Command.deprecated`; there is a whole
  `tests/test_deprecations.py`). The planned "deprecated marking"
  task was therefore **swapped out** and replaced from the alternate
  pool with Choice prefix matching, per the rule that generated
  features must not exist upstream.

The five resulting tasks are substantively different in behaviour,
rules, and interaction surface: dispatch/name resolution (aliases),
value parsing (Duration), value resolution semantics (Choice
prefixes), configuration/defaults plumbing (TOML), and introspection
(JSON Schema). No two are rewordings of one idea.

## Design decisions

- **Instructions pin the public API.** `instruction.md` is the only
  file the evaluated AI sees, so each one specifies the exact public
  surface the hidden tests exercise (names, signatures, error-message
  contents, edge cases) while leaving the implementation free. This
  is deliberate: the task tests a *specified feature*, not API
  guessing.
- **Reference solutions are patches, not branches.** Each
  `solution/solution.patch` applies cleanly with `git apply` to the
  pristine base commit; `solution/solve.sh` performs exactly that.
  Implementations were developed in scratch copies — the baseline
  checkout was never modified (verified clean at the end).
- **Regression selection is module-driven.** Each spec names the
  existing click test files closest to the modules it touches (e.g.
  `test_types` + `test_options.py` for Choice). The factory collects
  their node IDs with `pytest --collect-only` into
  `pass_to_pass.json`, so the regression set is exactly the real
  suite, not a hand-picked sample. One collection bug was found and
  fixed during the build: parametrized IDs containing spaces (e.g.
  `test_convert_valid[1h 30m-...]`) were initially dropped by an
  overly strict ID regex; the collector now accepts them and the
  emitted lists match full-file run counts.
- **`fail_to_pass` collection runs against a patched copy.** One
  feature test module imports the new module
  (`click.jsonschema`) at top level, so it cannot even be *collected*
  on the unpatched baseline. Node IDs are implementation-independent,
  so collecting them with the reference patch applied is sound; the
  nop validation still runs them against the raw baseline (where
  they fail — for that task, at collection, which is the honest
  baseline behaviour and still yields reward 0.0).
- **Mutation patches are single-hunk breaks.** Each mutation changes
  exactly one behaviour of the reference implementation (alias lookup
  key, the minute's length in seconds, the unique-prefix branch,
  default-map key casing, `additionalProperties`). If the feature
  tests are meaningful, each break must fail at least one — and each
  does (8 / 4 / 5 / 6 / 1 failing tests respectively).
- **Verifier rule is binary and total.** `tests/test.sh` runs every
  ID in `fail_to_pass.json` + `pass_to_pass.json`; reward is 1.0 iff
  all pass, else 0.0 — so a regression failure scores 0.0 exactly as
  the guide requires.

## Assumptions

- The evaluated AI works in the Docker environment built from
  `environment/Dockerfile` (repo at `/app/click`, click installed
  editable, pytest available); `test.sh` honours `CLICK_REPO_DIR` if
  the repo lives elsewhere.
- Building the Docker image needs network access (git clone +
  pip), declared via `allow_internet = true` in `task.toml`.
- Python 3.12 in the image, matching upstream's supported range and
  providing stdlib `tomllib` for the TOML task.

## Reused components

- pallets/click itself (BSD-3-Clause) as the target repository and
  the source of all regression tests.
- SWE-bench conventions for `fail_to_pass` / `pass_to_pass` lists.
- Harbor 0.25.0's own task-config JSON Schema (`harbor task schema`)
  as the authority for `task.toml`, and `harbor lint` as a static
  gate.
- The VerifiableBench prototype (parent folder): the factory's
  generate → check deterministically → keep replayable evidence
  methodology.

## Model / tool declarations

The reference implementations, feature tests, factory code,
instructions, and this documentation were authored with **Muse
(Kai)** assistance, directed and reviewed by Kamlesh Thakur, on
2026-12-06. No third-party code was copied into the reference
patches; they are original implementations against click's public
internals. Validation numbers in `validation/` are measured outputs
of the runs described there, not estimates.

## The Docker / Harbor limitation, honestly

This VM has no Docker, so **no Harbor trial was executed**: no agent
run, no Harbor nop run, no Harbor oracle run. What was verified:

- `harbor lint` (Harbor 0.25.0): **zero findings** on all 5 packages.
- `harbor task schema`: used to author `task.toml`.
- `harbor check tasks/duration-type`: attempted; its trial aborts
  with `FileNotFoundError: 'docker'` before any rubric evaluation
  (report preserved in `validation/harbor-check-report.json`).

The nop / oracle / mutation semantics were reproduced with pytest in
a venv against pristine copies of the baseline (logs in
`validation/`). The pytest reproduction runs the same test files and
the same patch application (`git apply`) that the Harbor verifier
and `solve.sh` use, but it is **not** a Harbor execution and is not
claimed as one. On a Docker-capable machine, `harbor run` with the
nop and oracle agents is the remaining verification step.
