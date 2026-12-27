@AGENTS.md

# Claude Code だけのルール

- 台帳の要約は SessionStart フックが自動で出す。出ていなければ `/task-status` を使う
- 台帳の操作は `/task-add` `/task-done` `/task-status`、別ツールへの引き継ぎは `/task-handoff` でも呼べる
- 共通のルールはここに書かず、`AGENTS.md` に書く
