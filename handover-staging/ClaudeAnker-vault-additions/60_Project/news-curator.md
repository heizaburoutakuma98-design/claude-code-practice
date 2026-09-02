---
type: project
status: in_progress
tags: [type/project, project/news-curator]
last_updated: 2026-09-02
---

# Project: news-curator

ニュースキュレーション配信アプリ。政治・経済・印刷・アート・地方創生orローカルビジネスから記事を選定し、MD+HTML(音声はbetter要件)で配信する。LINEまたはGoogle Chatへ無料枠内で自動配信することを目指す。

## 要件サマリ
- 配信対象: 政治2・経済2・印刷1・アート1・地方創生orローカルビジネス1(計7本)
- 共通必須: サマリ・概要・出典リンク
- 印刷/アートのみ追加: 岩野平三郎製紙所との接点・ビジネス展望
- 出力: MD + HTML(音声はbetter要件、NotebookLM Playwright自動化 or シンプルTTSを検討中)
- 配信: LINE Messaging API(無料枠月200通)またはGoogle Chat
- ローカルPC前提、mdはGitHub管理(private repo)
- ワンクリック/スマホから起動可能に
- 追加インフラは無料のもののみ

## 関連
- Hook: [[32_Hook/push-review-hook]] — push前セルフレビュー必須化(claude-code-practiceリポジトリに実装済み、claude-ankerへ複製予定)
- Agent実装: `31_Agents/01_news-curator/`(ローカルプロトタイプ、別セッションで作成。中身の棚卸しは未実施)
- Permanent: [[10_Permanent/vault-conventions-for-claude-code]]

## Daily Log
- [[05_Daily/2026-09-02]] — claude-anker(Private)リポジトリ作成、push前レビューHookをclaude-code-practice側で実装・検証、新規セッションへの引き継ぎ準備
