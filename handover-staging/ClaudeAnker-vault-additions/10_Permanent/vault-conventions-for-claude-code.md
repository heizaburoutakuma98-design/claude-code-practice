---
type: permanent
tags: [type/permanent, area/vault-ops, area/claude-code]
status: active
last_updated: 2026-09-02
---

# ClaudeAnker Vault運用規約(Claude Code連携)

Claude Codeセッションとの間でハンドオーバーを書き残す際の、保管場所・リンク・タグの規約。既存のvault構成([[00_Inbox]] 〜 [[91_temp]])に合わせている。新しいフォルダは作らず、既存フォルダの用途を以下のように定義する。

## フォルダの役割(既存構成に対するマッピング)

| フォルダ | 役割 |
|---|---|
| `05_Daily` | 日付ファイル(`YYYY-MM-DD.md`)。セッションの区切りごとに1つ作成する、その日の作業ログ兼ハンドオーバー |
| `60_Project` | プロジェクトのハブノート(1プロジェクト1ファイル)。関連するDaily/Skill/Agent/Permanentノートへのリンクを集約する |
| `20_MOC` | 複数プロジェクト・トピックを横断する索引が必要になったときのMap of Content(今は未使用。プロジェクトが増えたら`news-media-MOC.md`のような形で追加) |
| `30_Skills` | Claude Codeスキル(このセッションで使った`code-review`, `update-config`, `handover-doc`等)の使い方・運用ノウハウに関する参照ノート |
| `31_Agents` | エージェント実装そのもの(例: `31_Agents/01_news-curator/`)。コード資産 |
| `31_Harness` | Claude Codeハーネス設定(`.claude/settings.json`全般、ブランチ運用ルール等)に関する参照ノート |
| `32_Hook` | Hook(PreToolUse等)の実装・仕様に関する参照ノート。例: [[32_Hook/push-review-hook]] |
| `10_Permanent` | 恒久的な決定事項・調査結果・ビジネス知見(このノート自体もここに置く) |
| `90_Archive` | 終了したプロジェクト・古いDailyノートの退避先 |

## Dailyノート(ハンドオーバー)の書き方

- ファイル名: `05_Daily/YYYY-MM-DD.md`
- frontmatterに以下を必ず含める:
  - `status`: `in_progress` / `blocked` / `ready_for_review` / `done`
  - `decisions`: 決定事項と理由(却下した選択肢も含める)
  - `open_questions`: 未解決の論点
  - `next_actions`: 優先度(`critical`〜`low`)と担当(`人間` / `Claude(Claude Code)`)付きの具体アクション
  - `related_links`: 関連する `[[60_Project/...]]` `[[32_Hook/...]]` `[[31_Agents/...]]` `[[10_Permanent/...]]` へのwikilink

## リンクの張り方

- 本文中でも関連ノートは必ず `[[wikilink]]` で書く(グラフビュー・バックリンクで辿れるようにするため)
- `60_Project/*.md` の側に `## Daily Log` セクションを設け、関連するDailyノートへのリンクを都度追記していく(手動MOC)
- Dataviewプラグインがあれば、Projectノート側で以下のようなクエリで自動化できる:
  ```dataview
  LIST FROM #project/news-curator SORT file.name DESC
  ```

## タグの付け方

- `type/*` — ノート種別: `type/handover`, `type/project`, `type/skill`, `type/agent`, `type/permanent`
- `project/<slug>` — 所属プロジェクト(例: `project/news-curator`)
- `status/*` — 状態: `status/in_progress`, `status/blocked`, `status/ready_for_review`, `status/done`
- `repo/<name>` — 将来リポジトリを会社/副業/プライベート/共通の4つに分割した後、どのリポジトリに属するか(例: `repo/claude-anker`, `repo/common`)

## Claude Codeへの組み込み方

vault root(= `claude-anker` リポジトリのroot)の `CLAUDE.md` に、以下を追記しておくと、新規セッション開始時にClaudeが自動でこの規約とハンドオーバーを認識できる:

```markdown
## セッション開始時の確認事項
作業を始める前に、以下を必ず確認すること:
1. `05_Daily/` 内の最新の日付ファイルを読み、直前セッションからの引き継ぎ内容(decisions/open_questions/next_actions)を把握する
2. 関連する `60_Project/*.md` を読み、プロジェクト全体の文脈を把握する
3. 作業終了時は `05_Daily/<今日の日付>.md` を作成/更新し、このセッションでの決定事項・次アクションを記録する(既存があれば追記)
4. Hookに関する変更は `32_Hook/`、ハーネス設定に関する変更は `31_Harness/` に参照ノートを残す
```

これはまだ `claude-anker` リポジトリの `CLAUDE.md` には反映されていない(このセッションからclaude-ankerへの書き込み手段がなかったため)。新規セッションで実際に追記すること。

## Obsidianを開く

- Vault名: `ClaudeAnker`
- URIパターン: `obsidian://open?vault=ClaudeAnker&file=<拡張子なしパスをURLエンコード>`
- 例(このノート): `obsidian://open?vault=ClaudeAnker&file=10_Permanent%2Fvault-conventions-for-claude-code`
