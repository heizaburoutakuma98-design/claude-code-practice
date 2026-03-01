# AucFree アンティークコイン落札結果スクレイパー

[aucfree.com](https://aucfree.com) からヤフオクのアンティークコイン落札情報を収集・分析するPythonアプリです。

## ファイル構成

| ファイル | 説明 |
|---|---|
| `scraper.py` | requests + BeautifulSoup による軽量スクレイパー |
| `scraper_playwright.py` | Playwright によるブラウザ操作スクレイパー (Bot検出回避) |
| `analyze.py` | 収集データの分析・統計表示スクリプト |
| `requirements.txt` | 依存パッケージ |

## セットアップ

```bash
pip install -r requirements.txt

# Playwright を使う場合はブラウザもインストール
playwright install chromium
```

## 使い方

### 基本スクレイパー (requests版)

```bash
# デフォルトキーワードで実行
python scraper.py

# キーワードを指定
python scraper.py --keywords "アンティークコイン" "金貨 コイン" "古銭"

# ページ数・出力形式を指定
python scraper.py --max-pages 5 --format csv --output my_results

# 並び順を変更 (p2=高額順)
python scraper.py --sort p2 --max-pages 10
```

### Playwright版 (Bot検出対策)

```bash
python scraper_playwright.py

# ブラウザを表示してデバッグ
python scraper_playwright.py --no-headless
```

### 結果の分析

```bash
python analyze.py auction_results_20240101_120000.json
python analyze.py auction_results_20240101_120000.csv
```

## オプション一覧

### scraper.py / scraper_playwright.py

| オプション | デフォルト | 説明 |
|---|---|---|
| `--keywords` | 5種類のキーワード | 検索キーワード (スペース区切りで複数指定) |
| `--max-pages` | 3 | 1キーワードあたりの最大取得ページ数 |
| `--output` | auction_results | 出力ファイル名 (タイムスタンプが付加される) |
| `--format` | both | 出力形式 (csv / json / both) |
| `--delay` | 2.0 | リクエスト間の待機秒数 |
| `--sort` | t2 | 並び順 (t2=新着, p1=安い順, p2=高い順) |

## デフォルト検索キーワード

- アンティークコイン
- 古銭
- 金貨 アンティーク
- 銀貨 アンティーク
- 硬貨 コレクション

## 出力データ形式

### CSV / JSON の各フィールド

| フィールド | 説明 |
|---|---|
| `title` | 商品名 |
| `price` | 落札価格 (円) |
| `bids` | 入札数 |
| `end_date` | 終了日時 |
| `item_url` | 商品URL (aucfree.com) |
| `image_url` | 画像URL |
| `keyword` | 使用した検索キーワード |
| `scraped_at` | 取得日時 |

## 注意事項

- **利用規約の遵守**: aucfree.com の利用規約を必ず確認してください
- **サーバー負荷**: デフォルトの待機時間 (`--delay 2.0`) を短くしすぎないようにしてください
- **個人利用**: 収集したデータは個人的な調査・研究目的のみに使用してください
- **データの正確性**: 取得データの正確性は保証されません。重要な判断には公式サイトで確認してください
