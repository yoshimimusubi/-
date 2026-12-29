---
name: task-add
description: タスク台帳（TASKS.md）に新しいタスクを追加して push する。台帳にない作業を始めるとき、「台帳に入れて」「タスクに追加して」と頼まれたときに使う。
argument-hint: <タイトル> [実行場所: PC|Cloud|Dispatch]
---

`TASKS.md` の `## Active` 表に、新しいタスクを 1 行追加する。

1. `git pull --ff-only` と `git fetch origin` で最新にする（失敗したら理由を伝え、続けるか確認する）
2. ID は `T-<今日の日付 YYYYMMDD>-<連番2桁>`。ほかのブランチで使われた番号も避けるため、次で最大の番号を調べて +1 する

   ```bash
   d=$(TZ=Asia/Tokyo date +%Y%m%d)
   { cat TASKS.md; for r in $(git for-each-ref --format='%(refname)' refs/remotes/origin); do git show "$r:TASKS.md" 2>/dev/null; done; } | grep -oE "T-$d-[0-9]+" | sort -u | tail -1
   ```

   何も出なければ `01` から始める
3. 状態は、このセッションですぐ着手するなら `doing`、そうでなければ `todo`
4. 実行場所は、指定がなければ今の環境から判断する（PC なら `PC`、クラウドなら `Cloud`、Dispatch からの依頼なら `Dispatch`）
5. 最終更新は現在の JST（`TZ=Asia/Tokyo date '+%Y-%m-%d %H:%M'`）
6. 「次の一手」に、最初にやることを 1 文で書く
7. タイトルと次の一手に、API キー・パスワード・個人情報を含めない
8. `tasks: <ID> add` で commit し、現在の作業ブランチに push する
9. 追加した行を表示して終わる
