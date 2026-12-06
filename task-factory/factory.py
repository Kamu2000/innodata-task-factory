#!/usr/bin/env python3
"""Coding Task Factory — Innodata AI Hackathon, Track 1.

Reads the pallets/click repository at a pinned base commit and emits
Harbor-format FEATURE-DEVELOPMENT task packages. Each task is defined
declaratively in the SPECS registry below: an instruction file (the
only file the evaluated AI sees), a reference solution patch, a set of
new feature tests, a regression-test selection drawn from the existing
click suite, and a mutation patch used to prove the feature tests
actually detect broken implementations.

Usage:
    python3 factory.py build      # emit task packages into tasks/
    python3 factory.py validate   # run the local validation matrix
    python3 factory.py all        # build + validate

Local validation reproduces the Harbor nop/oracle semantics with
pytest (this machine has no Docker, so Harbor itself cannot execute
the tasks here; `harbor lint` is run separately for static checks):

    nop:      baseline + feature tests  -> feature tests FAIL,
              regression tests PASS     (Harbor reward would be 0.0)
    oracle:   baseline + solution patch + all tests -> ALL PASS
              (Harbor reward would be 1.0)
    mutation: oracle + one deliberate break in the reference
              implementation -> at least one feature test FAILS
"""

from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from dataclasses import dataclass, field
from pathlib import Path

FACTORY_DIR = Path(__file__).resolve().parent
ASSETS = FACTORY_DIR / "assets"
TASKS_DIR = FACTORY_DIR / "tasks"
VALIDATION_DIR = FACTORY_DIR / "validation"

BASELINE_REPO = Path(
    os.environ.get("CLICK_BASELINE_REPO", Path.home() / "workspace/innodata-click")
)
REPOSITORY_URL = "https://github.com/pallets/click"
BASE_COMMIT = "cf19179e8e2fd54c601378cec9e0d21bb12b6fb1"
VENV_PYTHON = Path(os.environ.get("CLICK_VENV_PYTHON", "/tmp/click-venv/bin/python"))


@dataclass(frozen=True)
class TaskSpec:
    slug: str
    title: str
    description: str
    difficulty: str
    patch: str  # file under assets/patches/
    test_file: str  # file under assets/tests/
    regression_files: tuple[str, ...]  # paths inside the click repo
    mutation: str  # file under assets/mutations/
    mutation_description: str
    tags: tuple[str, ...] = field(default_factory=tuple)

    @property
    def instruction(self) -> str:
        return f"{self.slug}.md"  # under assets/instructions/


SPECS: tuple[TaskSpec, ...] = (
    TaskSpec(
        slug="command-aliases",
        title="Command aliases for click.Group",
        description=(
            "Register a command under additional alias names that resolve "
            "in dispatch, help listing, and shell completion."
        ),
        difficulty="medium",
        patch="command-aliases.patch",
        test_file="test_command_aliases.py",
        regression_files=(
            "tests/test_commands.py",
            "tests/test_shell_completion.py",
            "tests/test_chain.py",
        ),
        mutation="command-aliases.patch",
        mutation_description=(
            "get_command looks aliases up under a mutated key, so alias "
            "resolution never succeeds."
        ),
        tags=("cli", "groups", "dispatch", "completion"),
    ),
    TaskSpec(
        slug="duration-type",
        title="Duration parameter type",
        description=(
            "Add click.Duration, a parameter type that parses strings "
            "like '1h30m' into datetime.timedelta values."
        ),
        difficulty="easy",
        patch="duration-type.patch",
        test_file="test_duration_type.py",
        regression_files=("tests/test_types",),
        mutation="duration-type.patch",
        mutation_description=(
            "The minute unit is worth 6 seconds instead of 60."
        ),
        tags=("parameter-types", "parsing", "datetime"),
    ),
    TaskSpec(
        slug="choice-prefix-matching",
        title="Unambiguous prefix matching for click.Choice",
        description=(
            "Add opt-in prefix matching to Choice: an unambiguous prefix "
            "of one choice resolves to it; ambiguous prefixes error."
        ),
        difficulty="easy",
        patch="choice-prefix-matching.patch",
        test_file="test_choice_prefix_matching.py",
        regression_files=("tests/test_types", "tests/test_options.py"),
        mutation="choice-prefix-matching.patch",
        mutation_description=(
            "The unique-prefix resolution branch is disabled, so prefixes "
            "never resolve."
        ),
        tags=("parameter-types", "choice", "parsing"),
    ),
    TaskSpec(
        slug="toml-config-defaults",
        title="TOML config-file defaults",
        description=(
            "Add click.toml_config_option, an eager option that fills "
            "option defaults from a TOML file section per command."
        ),
        difficulty="medium",
        patch="toml-config-defaults.patch",
        test_file="test_toml_config.py",
        regression_files=("tests/test_defaults.py", "tests/test_options.py"),
        mutation="toml-config-defaults.patch",
        mutation_description=(
            "Loaded defaults are stored under upper-cased keys, so they "
            "never match a parameter name and never apply."
        ),
        tags=("configuration", "decorators", "defaults", "toml"),
    ),
    TaskSpec(
        slug="json-schema-export",
        title="CLI structure export to JSON Schema",
        description=(
            "Add click.to_json_schema, introspecting a command tree into "
            "a JSON Schema document describing commands and parameters."
        ),
        difficulty="medium",
        patch="json-schema-export.patch",
        test_file="test_json_schema_export.py",
        regression_files=("tests/test_info_dict.py", "tests/test_imports.py"),
        mutation="json-schema-export.patch",
        mutation_description=(
            "additionalProperties is emitted as true instead of false."
        ),
        tags=("introspection", "json-schema", "tooling"),
    ),
)


# ---------------------------------------------------------------------------
# helpers
# ---------------------------------------------------------------------------


def run(cmd: list[str], cwd: Path, env: dict[str, str] | None = None) -> subprocess.CompletedProcess[str]:
    return subprocess.run(cmd, cwd=cwd, env=env, capture_output=True, text=True)


def copy_baseline(dest: Path) -> None:
    shutil.copytree(
        BASELINE_REPO,
        dest,
        ignore=shutil.ignore_patterns(".git", "__pycache__", ".pytest_cache"),
    )


def apply_patch(repo: Path, patch: Path) -> None:
    result = run(["git", "apply", str(patch)], cwd=repo)
    if result.returncode != 0:
        raise RuntimeError(f"git apply {patch} failed:\n{result.stdout}\n{result.stderr}")


def pytest_env(repo: Path) -> dict[str, str]:
    env = dict(os.environ)
    env["PYTHONPATH"] = str(repo / "src")
    return env


def collect_test_ids(repo: Path, targets: list[str]) -> list[str]:
    """Collect pytest node IDs for the given repo-relative targets."""
    result = run(
        [str(VENV_PYTHON), "-m", "pytest", "--collect-only", "-q",
         "-p", "no:cacheprovider", *targets],
        cwd=repo,
        env=pytest_env(repo),
    )
    if result.returncode != 0:
        raise RuntimeError(
            f"collection failed for {targets}:\n{result.stdout}\n{result.stderr}"
        )
    ids = [
        line.strip()
        for line in result.stdout.splitlines()
        if re.match(r"^tests/.+::.+$", line.strip())
    ]
    return sorted(ids)


def run_pytest(repo: Path, targets: list[str]) -> tuple[int, str]:
    result = run(
        [str(VENV_PYTHON), "-m", "pytest", "-q", "--tb=short",
         "-p", "no:cacheprovider", *targets],
        cwd=repo,
        env=pytest_env(repo),
    )
    return result.returncode, result.stdout + result.stderr


def parse_counts(output: str) -> tuple[int, int]:
    """Return (passed, failed) parsed from a pytest -q summary."""
    passed = failed = 0
    for match in re.finditer(r"(\d+) (passed|failed|error)", output):
        count, kind = int(match.group(1)), match.group(2)
        if kind == "passed":
            passed = count
        else:
            failed += count
    return passed, failed


# ---------------------------------------------------------------------------
# package emission
# ---------------------------------------------------------------------------

DOCKERFILE = """\
# {title}
# Environment for the {slug} task: pallets/click at the base commit.
FROM python:3.12.7-slim-bookworm

RUN apt-get update \\
    && apt-get install -y --no-install-recommends git \\
    && rm -rf /var/lib/apt/lists/*

RUN git clone https://github.com/pallets/click.git /app/click \\
    && git -C /app/click checkout {base_commit}

WORKDIR /app/click

RUN pip install --no-cache-dir -e . pytest==8.3.4
"""

SOLVE_SH = """\
#!/usr/bin/env bash
# Reference solution for the {slug} task: apply the reference patch.
set -eu
REPO_DIR="${{CLICK_REPO_DIR:-/app/click}}"
SOLUTION_DIR="$(cd "$(dirname "${{BASH_SOURCE[0]}}")" && pwd)"
cd "$REPO_DIR"
git apply "$SOLUTION_DIR/solution.patch"
"""

TEST_SH = """\
#!/usr/bin/env bash
# Verifier for the {slug} task.
# Runs the feature tests (fail_to_pass.json) and the regression tests
# (pass_to_pass.json) against the repository at $CLICK_REPO_DIR
# (default /app/click, matching environment/Dockerfile) and writes the
# Harbor reward to /logs/verifier/reward.txt: 1.0 iff every listed
# test passes, otherwise 0.0.
set -u
TESTS_DIR="$(cd "$(dirname "${{BASH_SOURCE[0]}}")" && pwd)"
export CLICK_TESTS_DIR="$TESTS_DIR"
REPO_DIR="${{CLICK_REPO_DIR:-/app/click}}"
cp "$TESTS_DIR"/test_*.py "$REPO_DIR/tests/"
cd "$REPO_DIR"
python3 - <<'PYEOF'
import json
import os
import subprocess
import sys

tests_dir = os.environ["CLICK_TESTS_DIR"]
ids = []
for name in ("fail_to_pass.json", "pass_to_pass.json"):
    with open(os.path.join(tests_dir, name)) as f:
        ids.extend(json.load(f))

result = subprocess.run(
    [sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", *ids]
)
reward = "1.0" if result.returncode == 0 else "0.0"
os.makedirs("/logs/verifier", exist_ok=True)
with open("/logs/verifier/reward.txt", "w") as f:
    f.write(reward + "\\n")
print(f"reward: {{reward}}")
PYEOF
"""

TASK_TOML = """\
schema_version = "1.0"

[task]
name = "framiq/click-{slug}"
version = "1.0.0"
description = "{description}"
authors = [{{ name = "Kai (Muse Spark) for Kamlesh Thakur" }}]
keywords = {keywords}

[metadata]
difficulty = "{difficulty}"
category = "feature-development"
tags = {keywords}
repository = "{repository}"
base_commit = "{base_commit}"
license = "BSD-3-Clause"
factory_task = "{slug}"

[verifier]
timeout_sec = 600.0
environment_mode = "separate"

[agent]
timeout_sec = 1800.0

[environment]
build_timeout_sec = 900.0
cpus = 1
memory_mb = 2048
storage_mb = 10240
allow_internet = true
"""


def toml_keywords(tags: tuple[str, ...]) -> str:
    items = ", ".join(f'"{t}"' for t in ("click", "feature-development", *tags))
    return f"[{items}]"


def build() -> None:
    if not BASELINE_REPO.exists():
        raise SystemExit(f"baseline repo not found: {BASELINE_REPO}")

    with tempfile.TemporaryDirectory(prefix="task-factory-collect-") as tmp:
        pristine = Path(tmp) / "repo"
        copy_baseline(pristine)

        for spec in SPECS:
            pkg = TASKS_DIR / spec.slug
            if pkg.exists():
                shutil.rmtree(pkg)
            (pkg / "solution").mkdir(parents=True)
            (pkg / "tests").mkdir(parents=True)
            (pkg / "environment").mkdir(parents=True)

            # instruction.md — the only file the evaluated AI sees.
            shutil.copy(ASSETS / "instructions" / spec.instruction, pkg / "instruction.md")

            # solution/
            shutil.copy(ASSETS / "patches" / spec.patch, pkg / "solution" / "solution.patch")
            (pkg / "solution" / "solve.sh").write_text(
                SOLVE_SH.format(slug=spec.slug)
            )
            (pkg / "solution" / "solve.sh").chmod(0o755)

            # tests/: feature tests + SWE-bench-style ID lists + runner.
            shutil.copy(ASSETS / "tests" / spec.test_file, pkg / "tests" / spec.test_file)
            (pkg / "tests" / "test.sh").write_text(TEST_SH.format(slug=spec.slug))
            (pkg / "tests" / "test.sh").chmod(0o755)

            # fail_to_pass IDs are collected in a copy with the
            # reference patch applied: feature test modules may import
            # the new feature at module level, which cannot be
            # collected against the unpatched baseline. The node IDs
            # are identical either way.
            patched = Path(tmp) / f"patched-{spec.slug}"
            copy_baseline(patched)
            apply_patch(patched, ASSETS / "patches" / spec.patch)
            shutil.copy(
                ASSETS / "tests" / spec.test_file, patched / "tests" / spec.test_file
            )
            fail_to_pass = collect_test_ids(patched, [f"tests/{spec.test_file}"])
            shutil.rmtree(patched)
            pass_to_pass = collect_test_ids(pristine, list(spec.regression_files))

            (pkg / "tests" / "fail_to_pass.json").write_text(
                json.dumps(fail_to_pass, indent=2) + "\n"
            )
            (pkg / "tests" / "pass_to_pass.json").write_text(
                json.dumps(pass_to_pass, indent=2) + "\n"
            )

            # environment/ + task.toml
            (pkg / "environment" / "Dockerfile").write_text(
                DOCKERFILE.format(
                    title=spec.title, slug=spec.slug, base_commit=BASE_COMMIT
                )
            )
            (pkg / "task.toml").write_text(
                TASK_TOML.format(
                    slug=spec.slug,
                    description=spec.description,
                    difficulty=spec.difficulty,
                    keywords=toml_keywords(spec.tags),
                    repository=REPOSITORY_URL,
                    base_commit=BASE_COMMIT,
                )
            )
            print(
                f"built {spec.slug}: {len(fail_to_pass)} fail_to_pass, "
                f"{len(pass_to_pass)} pass_to_pass"
            )


# ---------------------------------------------------------------------------
# local validation (pytest reproduction of the Harbor reward semantics)
# ---------------------------------------------------------------------------


def validate_case(spec: TaskSpec, case: str, work_root: Path) -> dict[str, object]:
    repo = work_root / f"{spec.slug}-{case}"
    copy_baseline(repo)
    shutil.copy(ASSETS / "tests" / spec.test_file, repo / "tests" / spec.test_file)

    if case in ("oracle", "mutation"):
        apply_patch(repo, ASSETS / "patches" / spec.patch)
    if case == "mutation":
        apply_patch(repo, ASSETS / "mutations" / spec.mutation)

    feature_rc, feature_out = run_pytest(repo, [f"tests/{spec.test_file}"])
    reg_rc, reg_out = run_pytest(repo, list(spec.regression_files))

    log = (
        f"=== {spec.slug} / {case} ===\n"
        f"--- feature tests (pytest tests/{spec.test_file}) exit={feature_rc}\n"
        f"{feature_out}\n"
        f"--- regression tests (pytest {' '.join(spec.regression_files)}) exit={reg_rc}\n"
        f"{reg_out}\n"
    )
    VALIDATION_DIR.mkdir(parents=True, exist_ok=True)
    (VALIDATION_DIR / f"{spec.slug}-{case}.log").write_text(log)

    f_passed, f_failed = parse_counts(feature_out)
    r_passed, r_failed = parse_counts(reg_out)
    return {
        "feature_passed": f_passed,
        "feature_failed": f_failed,
        "regression_passed": r_passed,
        "regression_failed": r_failed,
    }


def validate() -> bool:
    ok = True
    rows: list[str] = []

    with tempfile.TemporaryDirectory(prefix="task-factory-validate-") as tmp:
        work_root = Path(tmp)
        for spec in SPECS:
            nop = validate_case(spec, "nop", work_root)
            oracle = validate_case(spec, "oracle", work_root)
            mutation = validate_case(spec, "mutation", work_root)

            nop_ok = nop["feature_failed"] >= 1 and nop["regression_failed"] == 0  # type: ignore[operator]
            oracle_ok = (
                oracle["feature_failed"] == 0 and oracle["regression_failed"] == 0  # type: ignore[operator]
            )
            mutation_ok = mutation["feature_failed"] >= 1  # type: ignore[operator]
            task_ok = nop_ok and oracle_ok and mutation_ok
            ok = ok and task_ok

            rows.append(
                f"| {spec.slug} | "
                f"{nop['feature_failed']} failed / {nop['regression_passed']} passed | "
                f"{oracle['feature_passed'] + oracle['regression_passed']} passed, 0 failed | "  # type: ignore[operator]
                f"{mutation['feature_failed']} failed | "
                f"{'PASS' if task_ok else 'FAIL'} |"
            )
            print(
                f"{spec.slug}: nop(feature_failed={nop['feature_failed']}, "
                f"regression_failed={nop['regression_failed']}) "
                f"oracle(feature={oracle['feature_passed']}p/{oracle['feature_failed']}f, "
                f"regression={oracle['regression_passed']}p/{oracle['regression_failed']}f) "
                f"mutation(feature_failed={mutation['feature_failed']}) "
                f"-> {'PASS' if task_ok else 'FAIL'}"
            )

    summary = (
        "# Validation summary\n\n"
        "Local pytest reproduction of the Harbor reward semantics "
        "(no Docker on this machine; see TECHNICAL_EXPLANATION.md).\n\n"
        "- **nop**: baseline + feature tests — feature tests must FAIL, "
        "regression tests must PASS (reward 0.0).\n"
        "- **oracle**: baseline + reference patch + all tests — ALL must "
        "PASS (reward 1.0).\n"
        "- **mutation**: oracle + one deliberate break — at least one "
        "feature test must FAIL.\n\n"
        "| task | nop (feature / regression) | oracle (all tests) | mutation (feature) | verdict |\n"
        "|---|---|---|---|---|\n" + "\n".join(rows) + "\n"
    )
    VALIDATION_DIR.mkdir(parents=True, exist_ok=True)
    (VALIDATION_DIR / "SUMMARY.md").write_text(summary)
    print(f"\nwrote {VALIDATION_DIR / 'SUMMARY.md'}")
    return ok


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("build", "validate", "all"))
    args = parser.parse_args()

    if args.command in ("build", "all"):
        build()
    if args.command in ("validate", "all"):
        return 0 if validate() else 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
