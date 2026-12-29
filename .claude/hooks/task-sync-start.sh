#!/usr/bin/env bash
# Pull the latest task ledger and print a summary of the open tasks.
# Claude Code runs this as a SessionStart hook; Codex and Antigravity run it by hand (see AGENTS.md).
# Never fails the session.

cd "${CLAUDE_PROJECT_DIR:-$(dirname "$0")/../..}" 2>/dev/null || exit 0
LEDGER="TASKS.md"

# macOS has no `timeout` by default; fall back to gtimeout or no limit.
with_timeout() {
  if command -v timeout >/dev/null 2>&1; then timeout 20 "$@"
  elif command -v gtimeout >/dev/null 2>&1; then gtimeout 20 "$@"
  else "$@"; fi
}

# Pull quietly; skip on no network, no upstream or a dirty tree.
if git rev-parse --abbrev-ref '@{u}' >/dev/null 2>&1; then
  with_timeout git pull --ff-only --quiet >/dev/null 2>&1 \
    || echo "[task-sync] git pull をスキップしました（オフライン・競合・未コミット変更のいずれか）。"
fi
with_timeout git fetch --quiet origin >/dev/null 2>&1 || true

[ -f "$LEDGER" ] || { echo "[task-sync] $LEDGER がありません。"; exit 0; }

# Every task row (Active and Archive) as "<source>TAB<row>": this ledger first, then each remote branch.
all_rows() {
  awk '/^\| T-/ { print "この台帳\t" $0 }' "$LEDGER"
  git for-each-ref --format='%(refname:short)' refs/remotes/origin 2>/dev/null | while read -r ref; do
    [ "$ref" = origin ] && continue   # origin/HEAD, an alias of main
    git show "$ref:$LEDGER" 2>/dev/null | awk -v src="${ref#origin/}" '/^\| T-/ { print src "\t" $0 }'
  done
}

# Old branches keep old copies of a row, so keep only the newest one per task (by 最終更新;
# this ledger wins a tie). The title is part of the key so that two tasks that were given
# the same ID by mistake both stay visible.
open_rows=$(all_rows | awk -F'\t' '
  {
    split($2, col, / *\| */)          # col: 2=ID 3=title 4=state 5=place 6=updated 7=next
    key = col[2] "|" col[3]
    if (!(key in row)) order[++n] = key
    else if ((col[6] "") <= (updated[key] "")) next
    row[key] = $2; src[key] = $1; state[key] = col[4]; updated[key] = col[6]
  }
  END {
    split("waiting doing todo", want, " ")
    for (w = 1; w <= 3; w++)
      for (i = 1; i <= n; i++)
        if (state[order[i]] == want[w]) print row[order[i]] " " src[order[i]] " |"
  }')

echo "## タスク台帳（$LEDGER）"
if [ -n "$open_rows" ]; then
  echo "「記録場所」がブランチ名の行は、今のブランチの台帳にはまだ入っていない。"
  echo
  echo "| ID | タイトル | 状態 | 実行場所 | 最終更新 | 次の一手 | 記録場所 |"
  echo "|---|---|---|---|---|---|---|"
  echo "$open_rows"
else
  echo "進行中のタスクはありません。"
fi

exit 0
