#!/usr/bin/env bash
# PreToolUse gate for `git push`: blocks the push until the current HEAD
# has been marked as self-reviewed via mark-push-reviewed.sh.
#
# Fires on every Bash call (no settings.json `if` prefix filter) and
# inspects the full command text itself, so chained commands like
# `git commit -m wip && git push` are still caught -- a prefix-only
# match on "git push" would miss these.
set -euo pipefail
cd "$(git rev-parse --show-toplevel 2>/dev/null || pwd)"

CMD="$(cat | jq -r '.tool_input.command // empty')"

# No `git push` anywhere in the command text -> nothing to gate.
if ! printf '%s' "$CMD" | grep -Eq '(^|[;&|`(]|[[:space:]])git[[:space:]]+push([[:space:]]|$)'; then
  exit 0
fi

MARKER=".claude/.push_review_ok"
HEAD_SHA="$(git rev-parse HEAD 2>/dev/null || echo "no-head")"

if [ -f "$MARKER" ] && [ "$(cat "$MARKER" 2>/dev/null)" = "$HEAD_SHA" ]; then
  exit 0
fi

REASON="push前のセルフレビュー・修正が未実施です(現在のHEAD: ${HEAD_SHA})。手順: 1) Agentツール(code-reviewスキルまたはサブエージェントでのセルフレビュー)でこのコミットの差分をレビューし、問題があれば修正してcommitする。2) レビュー完了後 'bash .claude/hooks/mark-push-reviewed.sh' を実行してこのHEADをレビュー済みとして記録する。3) その後 git push を再実行する。"

jq -n --arg reason "$REASON" \
  '{hookSpecificOutput:{hookEventName:"PreToolUse", permissionDecision:"deny", permissionDecisionReason:$reason}}'
