#!/usr/bin/env bash
# Reference solution for the choice-prefix-matching task: apply the reference patch.
set -eu
REPO_DIR="${CLICK_REPO_DIR:-/app/click}"
SOLUTION_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$REPO_DIR"
git apply "$SOLUTION_DIR/solution.patch"
