#!/usr/bin/env bash
# Verifier for the choice-prefix-matching task.
# Runs the feature tests (fail_to_pass.json) and the regression tests
# (pass_to_pass.json) against the repository at $CLICK_REPO_DIR
# (default /app/click, matching environment/Dockerfile) and writes the
# Harbor reward to /logs/verifier/reward.txt: 1.0 iff every listed
# test passes, otherwise 0.0.
set -u
TESTS_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
export CLICK_TESTS_DIR="$TESTS_DIR"
REPO_DIR="${CLICK_REPO_DIR:-/app/click}"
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
    f.write(reward + "\n")
print(f"reward: {reward}")
PYEOF
