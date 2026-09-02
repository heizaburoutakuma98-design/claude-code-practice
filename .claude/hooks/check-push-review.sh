#!/usr/bin/env bash
# PreToolUse gate for `git push`: blocks the push until the current HEAD
# has been marked as self-reviewed via mark-push-reviewed.sh.
set -euo pipefail
cd "$(git rev-parse --show-toplevel 2>/dev/null || pwd)"

MARKER=".claude/.push_review_ok"
HEAD_SHA="$(git rev-parse HEAD 2>/dev/null || echo "no-head")"

if [ -f "$MARKER" ] && [ "$(cat "$MARKER" 2>/dev/null)" = "$HEAD_SHA" ]; then
  exit 0
fi

REASON="push前のセルフレビュー・修正が未実施です(現在のHEAD: ${HEAD_SHA})。手順: 1) Agentツール(code-reviewスキルまたはサブエージェントでのセルフレビュー)でこのコミットの差分をレビューし、問題があれば修正してcommitする。2) レビュー完了後 'bash .claude/hooks/mark-push-reviewed.sh' を実行してこのHEADをレビュー済みとして記録する。3) その後 git push を再実行する。"

jq -n --arg reason "$REASON" \
  '{hookSpecificOutput:{hookEventName:"PreToolUse", permissionDecision:"deny", permissionDecisionReason:$reason}}'
