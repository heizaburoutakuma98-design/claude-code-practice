"""
落札結果分析スクリプト

scraper.py / scraper_playwright.py で取得した CSV/JSON データを分析します。
"""

import argparse
import json
import sys
from pathlib import Path
from collections import defaultdict
from typing import Optional
import csv


def load_json(file_path: Path) -> list[dict]:
    with open(file_path, encoding="utf-8") as f:
        data = json.load(f)
    if isinstance(data, dict) and "items" in data:
        return data["items"]
    if isinstance(data, list):
        return data
    return []


def load_csv(file_path: Path) -> list[dict]:
    with open(file_path, encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        rows = list(reader)
    # price を int に変換
    for row in rows:
        if row.get("price") and row["price"].lstrip("-").isdigit():
            row["price"] = int(row["price"])
        else:
            row["price"] = None
        if row.get("bids") and row["bids"].lstrip("-").isdigit():
            row["bids"] = int(row["bids"])
        else:
            row["bids"] = None
    return rows


def analyze(items: list[dict]) -> None:
    if not items:
        print("データがありません")
        return

    prices = [item["price"] for item in items if item.get("price") is not None]

    print("\n" + "=" * 70)
    print("【アンティークコイン落札結果 詳細分析】")
    print("=" * 70)

    # 基本統計
    print(f"\n■ 基本統計")
    print(f"  総件数          : {len(items):,} 件")
    print(f"  価格データあり  : {len(prices):,} 件")

    if prices:
        avg = sum(prices) // len(prices)
        print(f"  平均落札価格    : ¥{avg:,}")
        print(f"  最高落札価格    : ¥{max(prices):,}")
        print(f"  最低落札価格    : ¥{min(prices):,}")

        # 中央値
        sorted_prices = sorted(prices)
        mid = len(sorted_prices) // 2
        median = sorted_prices[mid] if len(sorted_prices) % 2 else (
            sorted_prices[mid - 1] + sorted_prices[mid]
        ) // 2
        print(f"  中央値          : ¥{median:,}")

    # 価格帯別分布
    print(f"\n■ 価格帯別分布")
    ranges = [
        (0, 1000, "¥1,000未満"),
        (1000, 5000, "¥1,000〜¥4,999"),
        (5000, 10000, "¥5,000〜¥9,999"),
        (10000, 50000, "¥10,000〜¥49,999"),
        (50000, 100000, "¥50,000〜¥99,999"),
        (100000, float("inf"), "¥100,000以上"),
    ]
    for low, high, label in ranges:
        count = sum(1 for p in prices if low <= p < high)
        bar = "█" * (count * 30 // (len(prices) or 1))
        print(f"  {label:<20} : {count:4,} 件  {bar}")

    # キーワード別統計
    keyword_items = defaultdict(list)
    for item in items:
        kw = item.get("keyword", "不明")
        keyword_items[kw].append(item)

    if len(keyword_items) > 1:
        print(f"\n■ キーワード別統計")
        for kw, kw_items in sorted(keyword_items.items()):
            kw_prices = [i["price"] for i in kw_items if i.get("price") is not None]
            avg = sum(kw_prices) // len(kw_prices) if kw_prices else 0
            print(f"  [{kw}]")
            print(f"    件数: {len(kw_items):,} / 平均: ¥{avg:,} / 最高: ¥{max(kw_prices or [0]):,}")

    # 高額落札TOP10
    print(f"\n■ 高額落札 TOP10")
    print("-" * 70)
    sorted_items = sorted(
        [i for i in items if i.get("price") is not None],
        key=lambda x: x["price"],
        reverse=True,
    )
    for rank, item in enumerate(sorted_items[:10], 1):
        price = item["price"]
        title = (item.get("title") or "")[:45]
        url = item.get("item_url") or ""
        print(f"  {rank:2}. ¥{price:>10,}  {title}")
        if url:
            print(f"        {url}")

    # 低額落札BOTTOM5
    if len(sorted_items) > 10:
        print(f"\n■ 低額落札 BOTTOM5")
        print("-" * 70)
        for item in sorted_items[-5:]:
            price = item["price"]
            title = (item.get("title") or "")[:45]
            print(f"    ¥{price:>10,}  {title}")

    print("=" * 70)


def main():
    parser = argparse.ArgumentParser(
        description="落札結果分析スクリプト",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
使用例:
  python analyze.py auction_results_20240101_120000.json
  python analyze.py auction_results_20240101_120000.csv
        """,
    )
    parser.add_argument("file", help="分析するファイルパス (CSV または JSON)")
    args = parser.parse_args()

    file_path = Path(args.file)
    if not file_path.exists():
        print(f"エラー: ファイルが見つかりません: {file_path}")
        sys.exit(1)

    suffix = file_path.suffix.lower()
    if suffix == ".json":
        items = load_json(file_path)
    elif suffix == ".csv":
        items = load_csv(file_path)
    else:
        print(f"エラー: 未対応のファイル形式: {suffix} (json または csv を指定してください)")
        sys.exit(1)

    analyze(items)


if __name__ == "__main__":
    main()
