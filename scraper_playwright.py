"""
AucFree アンティークコイン落札結果スクレイパー (Playwright版)

Bot検出を回避するため Playwright を使用してブラウザ操作でスクレイピングします。
"""

import argparse
import json
import logging
import random
import time
from dataclasses import asdict, dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Optional
import csv

from playwright.sync_api import sync_playwright, Page, Browser, TimeoutError as PlaywrightTimeout

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)
logger = logging.getLogger(__name__)

BASE_URL = "https://aucfree.com/search"

DEFAULT_KEYWORDS = [
    "アンティークコイン",
    "古銭",
    "金貨 アンティーク",
    "銀貨 アンティーク",
    "硬貨 コレクション",
]


@dataclass
class AuctionItem:
    title: str
    price: Optional[int]
    bids: Optional[int]
    end_date: Optional[str]
    item_url: Optional[str]
    image_url: Optional[str]
    keyword: str
    scraped_at: str = field(default_factory=lambda: datetime.now().isoformat())

    def to_dict(self) -> dict:
        return asdict(self)


def parse_price(text: str) -> Optional[int]:
    if not text:
        return None
    cleaned = text.replace(",", "").replace("円", "").replace("¥", "").strip()
    digits = "".join(c for c in cleaned if c.isdigit())
    return int(digits) if digits else None


def parse_bids(text: str) -> Optional[int]:
    if not text:
        return None
    digits = "".join(c for c in text if c.isdigit())
    return int(digits) if digits else None


def extract_items_from_page(page: Page, keyword: str) -> list[AuctionItem]:
    """Playwright Page オブジェクトから落札情報を抽出する"""
    items = []

    # JavaScript でページの構造を解析
    try:
        page_data = page.evaluate("""
            () => {
                const results = [];
                // aucfree.com の商品セレクターパターンを試みる
                const selectors = [
                    'div.item', 'li.item', 'div.product-item',
                    'div.auction-item', 'div.search-result-item',
                    'div.items > div', 'ul.items > li',
                    'div.item-wrap', 'div.result-item',
                    'table.result tbody tr',
                ];

                let elements = [];
                for (const sel of selectors) {
                    const found = document.querySelectorAll(sel);
                    if (found.length > 0) {
                        elements = Array.from(found);
                        break;
                    }
                }

                for (const el of elements) {
                    const titleEl = (
                        el.querySelector('a[class*="title"]') ||
                        el.querySelector('p[class*="title"]') ||
                        el.querySelector('h3') || el.querySelector('h4') ||
                        el.querySelector('.name') || el.querySelector('a')
                    );
                    if (!titleEl) continue;

                    const title = titleEl.textContent?.trim();
                    if (!title || title.length < 2) continue;

                    const link = el.querySelector('a[href]');
                    const href = link?.getAttribute('href') || '';
                    const itemUrl = href.startsWith('http')
                        ? href
                        : href.startsWith('/') ? 'https://aucfree.com' + href : null;

                    const priceEl = (
                        el.querySelector('[class*="price"]') ||
                        el.querySelector('[class*="amount"]')
                    );
                    const price = priceEl?.textContent?.trim() || null;

                    const bidsEl = (
                        el.querySelector('[class*="bid"]') ||
                        el.querySelector('[class*="count"]')
                    );
                    const bids = bidsEl?.textContent?.trim() || null;

                    const dateEl = (
                        el.querySelector('[class*="date"]') ||
                        el.querySelector('time') ||
                        el.querySelector('[class*="end"]')
                    );
                    const endDate = dateEl?.textContent?.trim() || null;

                    const img = el.querySelector('img');
                    const imageUrl = img?.src || null;

                    results.push({ title, price, bids, endDate, itemUrl, imageUrl });
                }
                return results;
            }
        """)

        for data in page_data:
            if not data.get("title"):
                continue
            item = AuctionItem(
                title=data["title"],
                price=parse_price(data.get("price") or ""),
                bids=parse_bids(data.get("bids") or ""),
                end_date=data.get("endDate"),
                item_url=data.get("itemUrl"),
                image_url=data.get("imageUrl"),
                keyword=keyword,
            )
            items.append(item)

    except Exception as e:
        logger.error(f"JavaScript評価エラー: {e}")

    return items


def get_total_pages_playwright(page: Page) -> int:
    """ページ数を取得する"""
    try:
        pages = page.evaluate("""
            () => {
                const pager = (
                    document.querySelector('[class*="pager"]') ||
                    document.querySelector('.pagination') ||
                    document.querySelector('[class*="paginate"]')
                );
                if (!pager) return 1;
                const links = pager.querySelectorAll('a');
                const nums = Array.from(links)
                    .map(a => parseInt(a.textContent?.trim() || ''))
                    .filter(n => !isNaN(n) && n > 0);
                return nums.length ? Math.max(...nums) : 1;
            }
        """)
        return int(pages)
    except Exception:
        return 1


def scrape_with_playwright(
    keywords: list[str],
    max_pages: int = 3,
    delay: float = 2.0,
    headless: bool = True,
) -> list[AuctionItem]:
    """Playwright を使って落札情報をスクレイピングする"""
    all_items: list[AuctionItem] = []

    with sync_playwright() as p:
        browser: Browser = p.chromium.launch(
            headless=headless,
            args=[
                "--no-sandbox",
                "--disable-blink-features=AutomationControlled",
                "--disable-dev-shm-usage",
            ],
        )

        context = browser.new_context(
            viewport={"width": 1280, "height": 800},
            user_agent=(
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                "AppleWebKit/537.36 (KHTML, like Gecko) "
                "Chrome/122.0.0.0 Safari/537.36"
            ),
            locale="ja-JP",
            timezone_id="Asia/Tokyo",
        )

        # Bot検出を回避するためのスクリプト
        context.add_init_script("""
            Object.defineProperty(navigator, 'webdriver', { get: () => undefined });
            Object.defineProperty(navigator, 'plugins', { get: () => [1, 2, 3] });
        """)

        page = context.new_page()

        for keyword in keywords:
            logger.info(f"キーワード '{keyword}' で検索開始")
            keyword_items: list[AuctionItem] = []

            for page_num in range(1, max_pages + 1):
                # URLを構築
                encoded_kw = keyword.replace(" ", "+")
                url = f"{BASE_URL}?q={encoded_kw}&o=t2"
                if page_num > 1:
                    url += f"&p={page_num}"

                logger.info(f"  ページ {page_num}: {url}")

                try:
                    page.goto(url, wait_until="networkidle", timeout=30000)
                    # ページが読み込まれるまで待機
                    page.wait_for_timeout(random.randint(1000, 2000))
                except PlaywrightTimeout:
                    logger.warning(f"  タイムアウト: ページ {page_num}")
                    break
                except Exception as e:
                    logger.error(f"  ページ読み込みエラー: {e}")
                    break

                # ページ数の確認 (最初のページのみ)
                if page_num == 1:
                    total_pages = get_total_pages_playwright(page)
                    actual_max = min(max_pages, total_pages)
                    logger.info(f"  総ページ数: {total_pages} (最大 {actual_max} ページ)")

                items = extract_items_from_page(page, keyword)
                if not items:
                    logger.info(f"  ページ {page_num}: 商品が見つかりませんでした")
                    break

                keyword_items.extend(items)
                logger.info(f"  ページ {page_num}: {len(items)} 件取得 (累計: {len(keyword_items)} 件)")

                if page_num < actual_max:
                    wait = delay + random.uniform(0.5, 1.5)
                    page.wait_for_timeout(int(wait * 1000))

            all_items.extend(keyword_items)

            # キーワード間の待機
            if keyword != keywords[-1]:
                wait = delay + random.uniform(1.0, 2.0)
                logger.info(f"次のキーワードまで {wait:.1f}秒 待機...")
                time.sleep(wait)

        browser.close()

    return all_items


def save_csv(items: list[AuctionItem], output_path: Path) -> None:
    if not items:
        return
    fieldnames = list(items[0].to_dict().keys())
    with open(output_path, "w", newline="", encoding="utf-8-sig") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        for item in items:
            writer.writerow(item.to_dict())
    logger.info(f"CSV保存: {output_path} ({len(items)} 件)")


def save_json(items: list[AuctionItem], output_path: Path) -> None:
    if not items:
        return
    data = {
        "scraped_at": datetime.now().isoformat(),
        "total_count": len(items),
        "items": [item.to_dict() for item in items],
    }
    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    logger.info(f"JSON保存: {output_path} ({len(items)} 件)")


def print_summary(items: list[AuctionItem]) -> None:
    if not items:
        print("\n取得結果: 0 件")
        return

    prices = [item.price for item in items if item.price is not None]

    print("\n" + "=" * 60)
    print("【落札結果サマリー】")
    print("=" * 60)
    print(f"取得件数        : {len(items):,} 件")
    if prices:
        print(f"平均落札価格    : ¥{sum(prices) // len(prices):,}")
        print(f"最高落札価格    : ¥{max(prices):,}")
        print(f"最低落札価格    : ¥{min(prices):,}")

    print("\n【上位10件 (価格順)】")
    print("-" * 60)
    sorted_items = sorted(
        [i for i in items if i.price is not None],
        key=lambda x: x.price,
        reverse=True,
    )
    for i, item in enumerate(sorted_items[:10], 1):
        print(f"{i:2}. ¥{item.price:>10,}  {item.title[:40]}")
    print("=" * 60)


def main():
    parser = argparse.ArgumentParser(
        description="AucFree アンティークコイン落札結果スクレイパー (Playwright版)",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
使用例:
  python scraper_playwright.py
  python scraper_playwright.py --keywords "アンティークコイン" "金貨"
  python scraper_playwright.py --max-pages 5 --no-headless
        """,
    )
    parser.add_argument(
        "--keywords",
        nargs="+",
        default=DEFAULT_KEYWORDS,
        help="検索キーワード",
    )
    parser.add_argument("--max-pages", type=int, default=3, help="最大ページ数")
    parser.add_argument("--output", default="auction_results", help="出力ファイル名")
    parser.add_argument(
        "--format",
        choices=["csv", "json", "both"],
        default="both",
        help="出力フォーマット",
    )
    parser.add_argument("--delay", type=float, default=2.0, help="待機秒数")
    parser.add_argument(
        "--no-headless",
        action="store_true",
        help="ブラウザを表示する (デバッグ用)",
    )
    args = parser.parse_args()

    print("=" * 60)
    print("AucFree アンティークコイン落札結果スクレイパー (Playwright版)")
    print("=" * 60)
    print(f"検索キーワード: {', '.join(args.keywords)}")
    print(f"最大ページ数  : {args.max_pages}")
    print("=" * 60)

    all_items = scrape_with_playwright(
        keywords=args.keywords,
        max_pages=args.max_pages,
        delay=args.delay,
        headless=not args.no_headless,
    )

    # 重複除去
    seen = set()
    unique_items = []
    for item in all_items:
        key = item.item_url or item.title
        if key not in seen:
            seen.add(key)
            unique_items.append(item)

    logger.info(f"重複除去後: {len(unique_items)} 件")

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    output_base = f"{args.output}_{timestamp}"

    if args.format in ("csv", "both"):
        save_csv(unique_items, Path(f"{output_base}.csv"))
    if args.format in ("json", "both"):
        save_json(unique_items, Path(f"{output_base}.json"))

    print_summary(unique_items)


if __name__ == "__main__":
    main()
