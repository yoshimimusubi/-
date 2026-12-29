# TASKS

PC・スマホ・クラウドで共有するタスク台帳（Claude Code・Codex・Antigravity 共通）。
運用ルールは `AGENTS.md`、仕様は `docs/task-sync/REQUIREMENTS.md` を参照。

- 状態: `todo` / `doing` / `waiting`（判断・返信待ち） / `done`
- 実行場所: `PC` / `Cloud` / `Dispatch`
- 最終更新は JST。API キー・パスワード・個人情報は書かない

## Active

| ID | タイトル | 状態 | 実行場所 | 最終更新 | 次の一手 |
|---|---|---|---|---|---|
| T-20261229-02 | 文字と写真から、見た目のよい手順書・マニュアルを作れるツールの制作 | waiting | Cloud | 2026-12-29 15:20 | 「手順書アトリエ」ができた（claude.ai の本人だけのページ、コードは `manual-studio/`）。iPhone で開いて、AI の下書きと PDF の保存が動くか、見た目 6 種類が好みに合うかを見て、直したい点を返してもらう |
| T-20261227-01 | ワークフロー・スキル・ツール連携の見直し（共通ルール化） | waiting | Cloud | 2026-12-29 12:18 | 共通ルールとスキルは PR 8 で反映。残りは PC 側の調査。調査セッションで読み取りの許可を出す（本人）→ 変更案の一覧を報告 |
| T-20260927-01 | PC⇔スマホ タスク相互管理のセットアップ | waiting | Cloud | 2026-09-27 15:40 | PC で `docs/task-sync/PC_SETUP_PROMPT.md` のプロンプトを実行（本人） |
| T-20261226-02 | Web ページの見た目ルール（DESIGN.md）と自動チェック Skill の導入 | done | Cloud | 2026-12-26 07:27 | 完了。`DESIGN.md` と Skill `ui-check`（PR 7 でマージ） |
| T-20261224-04 | Blender でオリジナル四足獣型メカ「峰風」のリアルモデル制作（リグ・歩行アニメ付き） | done | Cloud | 2026-12-26 02:04 | 完了。`blender/minekaze/` に一式（PR 4 でマージ） |

## Archive
