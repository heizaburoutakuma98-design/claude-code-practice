---
type: skill
tags: [type/hook, area/claude-code, project/news-curator]
status: active
last_updated: 2026-09-02
---

# push前セルフレビュー必須化Hook

`git push`を実行する前に、サブエージェント(またはClaude自身)によるセルフレビュー・修正が完了していることを強制するClaude Code Hook。

## 現在の実装場所

`heizaburoutakuma98-design/claude-code-practice` リポジトリ、ブランチ `claude/news-delivery-skill-fwkcda`

- `.claude/settings.json` — PreToolUse(matcher: `Bash`)にHookを登録
- `.claude/hooks/check-push-review.sh` — 本体。stdinのコマンド全文に`git push`が含まれるかを正規表現で検出し、含まれていれば`.claude/.push_review_ok`マーカーと現在のHEAD SHAを比較。一致しなければpermissionDecision: denyでブロックする
- `.claude/hooks/mark-push-reviewed.sh` — レビュー完了後に実行し、現在のHEAD SHAをマーカーとして記録するスクリプト
- `.gitignore` に `.claude/.push_review_ok` を追加済み(ローカルの一時状態のため)

`claude-anker` にはまだ複製されていない。新規セッションでこの3ファイル+.gitignoreエントリをそのままコピーすること。

## 仕組み

1. `git push`(または`git commit && git push`のような複合コマンド)を実行しようとすると、Hookが起動
2. 現在のHEAD SHAが `.claude/.push_review_ok` の内容と一致しなければブロックし、「セルフレビューしてからmark-push-reviewed.shを実行せよ」という指示を返す
3. Claudeがcode-reviewスキル等でセルフレビュー・修正・コミットを行う
4. `bash .claude/hooks/mark-push-reviewed.sh` を実行し、新しいHEAD SHAをマーカーに記録
5. 再度 `git push` すると、マーカーとHEADが一致するため通過する

## セルフレビューで見つかった既知の制約

- **マーカーは自己申告制**。実際にレビューせず`mark-push-reviewed.sh`を実行すれば通せてしまう。外部証跡(CI・署名済みレビュー等)による強制ではない
- ローカルHEADと実際にpushされる内容が一致しない特殊なrefspec指定(`git push origin B:main`等)までは検知していない。通常の「現在のブランチをpushする」使い方であれば問題ない
- 当初、settings.json側の `if` プレフィックスマッチ(`Bash(git push*)`)のみで判定していたが、`git commit -m wip && git push` のような複合コマンドがすり抜けるバグがあった → スクリプト側でコマンド全文を正規表現チェックする方式に変更して修正済み

## 関連
- [[60_Project/news-curator]]
- [[10_Permanent/vault-conventions-for-claude-code]]
