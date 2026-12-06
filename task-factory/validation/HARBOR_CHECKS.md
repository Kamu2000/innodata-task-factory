# Harbor CLI checks — what ran locally and what needs Docker

Harbor 0.25.0 (`~/workspace/.harbor-venv/bin/harbor`), run 2026-12-06
against the five packages in `tasks/`. This machine has **no Docker**,
so no Harbor trial (agent, nop, or oracle execution) can run here.

## Ran successfully

- `harbor task schema` — printed the task-config JSON Schema; the
  `task.toml` files were authored against it (`[task]` PackageInfo
  with `org/name` name and `Author` objects, `[metadata]` free-form
  fields for repository / base_commit / license).
- `harbor lint tasks/command-aliases tasks/duration-type
  tasks/choice-prefix-matching tasks/toml-config-defaults
  tasks/json-schema-export` — **exit 0, zero findings** on the final
  packages. (Two earlier lint rounds drove fixes: `task.name` had to
  be in `org/name` format, `task.authors` had to be `Author` objects,
  and `[verifier] environment_mode = "separate"` had to be set
  explicitly.)

## Attempted, blocked by the missing Docker

- `harbor check tasks/duration-type` — the command started and
  created a check job, but its trial failed before any rubric
  evaluation with:

  ```
  Check trial failed with FileNotFoundError: [Errno 2] No such file or directory: 'docker'
  ```

  Full report preserved as `validation/harbor-check-report.json`.

## Not attempted (require Docker by construction)

- `harbor run` / trial execution of the tasks (agent, nop, and oracle
  runs). Their reward semantics are reproduced locally with pytest —
  see `validation/SUMMARY.md` and the per-case logs in this folder.
  On a machine with Docker, the expected Harbor outcomes are:
  nop (tests only) → reward 0.0; oracle (`solution/solve.sh` then
  tests) → reward 1.0; any regression failure → 0.0. The verifier
  (`tests/test.sh`) implements exactly that rule.
