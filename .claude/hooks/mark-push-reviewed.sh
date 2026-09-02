#!/usr/bin/env bash
# Run this after completing a subagent self-review (and any resulting fixes/commits)
# to mark the current HEAD as cleared for `git push`.
set -euo pipefail
cd "$(git rev-parse --show-toplevel 2>/dev/null || pwd)"

mkdir -p .claude
git rev-parse HEAD > .claude/.push_review_ok
echo "Marked HEAD $(cat .claude/.push_review_ok) as reviewed for push."
