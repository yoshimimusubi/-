---
name: task-done
description: タスク台帳（TASKS.md）のタスクを完了（done）にして push する。「完了にして」「台帳を閉じて」と頼まれたとき、頼まれた作業が終わりユーザーの確認も要らないときに使う。
argument-hint: <タスクID> [完了メモ]
---

1. `git pull --ff-only` で台帳を最新にする
2. 指定 ID の行の状態を `done`、最終更新を現在の JST、「次の一手」を完了メモ（なければ「完了」）にする
   - ID が見つからなければ候補を示して確認する
3. 今月の `done` は `## Active` に残す。先月以前の `done` が残っていれば、`## Archive` の下の `### YYYY-MM`（最終更新の月）へ移す。見出しがなければ作る
4. `tasks: <ID> done` で commit し、現在の作業ブランチに push する
5. 残っている `waiting` / `doing` の件数を 1 行で伝えて終わる
