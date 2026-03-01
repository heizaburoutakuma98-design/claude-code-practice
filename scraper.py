"""
AucFree アンティークコイン落札結果スクレイパー

aucfree.com からヤフオクのアンティークコイン落札情報を取得します。
"""

import argparse
import csv
import json
import logging
import random
import time
from dataclasses import asdict, dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Optional

import requests
from bs4 import BeautifulSoup

# ログ設定
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)
logger = logging.getLogger(__name__)

BASE_URL = "https://aucfree.com/search"

# アンティークコイン関連の検索キーワード
DEFAULT_KEYWORDS = [
    "アンティークコイン",
    "古銭",
    "金貨 アンティーク",
    "銀貨 アンティーク",
    "硬貨 コレクション",
]

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/122.0.0.0 Safari/537.36"
    ),
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,*/*;q=0.8",
    "Accept-Language": "ja,en-US;q=0.9,en;q=0.8",
    "Accept-Encoding": "gzip, deflate, br",
    "Connection": "keep-alive",
    "Upgrade-Insecure-Requests": "1",
    "Sec-Fetch-Dest": "document",
    "Sec-Fetch-Mode": "navigate",
    "Sec-Fetch-Site": "none",
    "Sec-Fetch-User": "?1",
    "Cache-Control": "max-age=0",
}


@dataclass
class AuctionItem:
    """落札アイテムデータ"""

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


def fetch_page(session: requests.Session, url: str, retries: int = 3) -> Optional[BeautifulSoup]:
    """ページを取得して BeautifulSoup オブジェクトを返す"""
    for attempt in range(retries):
        try:
            response = session.get(url, headers=HEADERS, timeout=15)
            if response.status_code == 200:
                return BeautifulSoup(response.text, "lxml")
            elif response.status_code == 429:
                wait = 2 ** (attempt + 2)
                logger.warning(f"レートリミット: {wait}秒待機します")
                time.sleep(wait)
            else:
                logger.warning(f"HTTP {response.status_code}: {url}")
                return None
        except requests.RequestException as e:
            logger.error(f"リクエストエラー (試行 {attempt + 1}/{retries}): {e}")
            if attempt < retries - 1:
                time.sleep(2 ** attempt)
    return None


def parse_price(price_text: str) -> Optional[int]:
    """価格テキストから整数を抽出する"""
    if not price_text:
        return None
    cleaned = price_text.replace(",", "").replace("円", "").replace("¥", "").strip()
    digits = "".join(c for c in cleaned if c.isdigit())
    return int(digits) if digits else None


def parse_bids(bids_text: str) -> Optional[int]:
    """入札数テキストから整数を抽出する"""
    if not bids_text:
        return None
    digits = "".join(c for c in bids_text if c.isdigit())
    return int(digits) if digits else None


def parse_items(soup: BeautifulSoup, keyword: str) -> list[AuctionItem]:
    """BeautifulSoup から落札アイテムを解析する"""
    items = []

    # aucfree.com の商品リスト要素を探す
    # 複数のセレクターを試みる (サイト構造に対応)
    selectors = [
        "div.item",
        "li.item",
        "div.product",
        "div.auction-item",
        "table.result tr",
        "div.search-result-item",
        "ul.item-list > li",
        "div.items-wrap div.item-wrap",
    ]

    container = None
    for selector in selectors:
        found = soup.select(selector)
        if found:
            container = found
            logger.debug(f"セレクター '{selector}' で {len(found)} 件ヒット")
            break

    if not container:
        # フォールバック: テーブル行を探す
        rows = soup.find_all("tr")
        if rows:
            container = rows[1:]  # ヘッダー行をスキップ

    if not container:
        logger.warning("商品リストが見つかりませんでした。HTML構造を確認してください。")
        return items

    for element in container:
        try:
            item = _parse_single_item(element, keyword)
            if item:
                items.append(item)
        except Exception as e:
            logger.debug(f"アイテム解析エラー: {e}")
            continue

    return items


def _parse_single_item(element: BeautifulSoup, keyword: str) -> Optional[AuctionItem]:
    """単一アイテム要素を解析する"""
    # タイトルを取得
    title_elem = (
        element.find("a", class_=lambda c: c and "title" in c.lower() if c else False)
        or element.find("p", class_=lambda c: c and "title" in c.lower() if c else False)
        or element.find("h3")
        or element.find("h4")
        or element.find("a")
    )
    if not title_elem:
        return None

    title = title_elem.get_text(strip=True)
    if not title or len(title) < 2:
        return None

    # アイテムURL
    link = element.find("a", href=True)
    item_url = None
    if link:
        href = link["href"]
        if href.startswith("http"):
            item_url = href
        elif href.startswith("/"):
            item_url = "https://aucfree.com" + href

    # 価格を取得
    price_elem = (
        element.find(class_=lambda c: c and "price" in c.lower() if c else False)
        or element.find("span", string=lambda s: s and "円" in s if s else False)
        or element.find("td", class_="price")
    )
    price = parse_price(price_elem.get_text(strip=True)) if price_elem else None

    # 入札数を取得
    bids_elem = element.find(
        class_=lambda c: c and ("bid" in c.lower() or "count" in c.lower()) if c else False
    )
    bids = parse_bids(bids_elem.get_text(strip=True)) if bids_elem else None

    # 終了日を取得
    date_elem = (
        element.find(class_=lambda c: c and "date" in c.lower() if c else False)
        or element.find("time")
        or element.find("td", class_="date")
    )
    end_date = date_elem.get_text(strip=True) if date_elem else None

    # 画像URLを取得
    img = element.find("img", src=True)
    image_url = img["src"] if img else None

    return AuctionItem(
        title=title,
        price=price,
        bids=bids,
        end_date=end_date,
        item_url=item_url,
        image_url=image_url,
        keyword=keyword,
    )


def build_search_url(keyword: str, page: int = 1, sort: str = "t2") -> str:
    """検索URLを構築する"""
    # o=t2: 新着順, o=p1: 価格昇順, o=p2: 価格降順
    params = {
        "q": keyword,
        "o": sort,
    }
    if page > 1:
        params["p"] = str(page)

    param_str = "&".join(f"{k}={requests.utils.quote(str(v))}" for k, v in params.items())
    return f"{BASE_URL}?{param_str}"


def get_total_pages(soup: BeautifulSoup) -> int:
    """ページ数を取得する"""
    # ページネーション要素を探す
    pagination = soup.find(class_=lambda c: c and "pager" in c.lower() if c else False)
    if not pagination:
        pagination = soup.find("ul", class_="pagination")

    if pagination:
        page_links = pagination.find_all("a")
        page_numbers = []
        for link in page_links:
            text = link.get_text(strip=True)
            if text.isdigit():
                page_numbers.append(int(text))
        if page_numbers:
            return max(page_numbers)

    return 1


def scrape_keyword(
    session: requests.Session,
    keyword: str,
    max_pages: int = 5,
    delay: float = 2.0,
) -> list[AuctionItem]:
    """指定キーワードで落札情報をスクレイピングする"""
    all_items = []
    logger.info(f"キーワード '{keyword}' で検索開始")

    for page in range(1, max_pages + 1):
        url = build_search_url(keyword, page=page)
        logger.info(f"  ページ {page}/{max_pages}: {url}")

        soup = fetch_page(session, url)
        if not soup:
            logger.warning(f"  ページ {page} の取得に失敗しました")
            break

        # 最初のページでページ数を確認
        if page == 1:
            total_pages = get_total_pages(soup)
            actual_max = min(max_pages, total_pages)
            logger.info(f"  総ページ数: {total_pages} (最大 {actual_max} ページ取得)")

        items = parse_items(soup, keyword)
        if not items:
            logger.info(f"  ページ {page}: 商品が見つかりませんでした")
            break

        all_items.extend(items)
        logger.info(f"  ページ {page}: {len(items)} 件取得 (累計: {len(all_items)} 件)")

        if page < actual_max:
            # サーバー負荷軽減のためランダムな待機
            wait_time = delay + random.uniform(0.5, 1.5)
            time.sleep(wait_time)

    return all_items


def save_csv(items: list[AuctionItem], output_path: Path) -> None:
    """落札データを CSV ファイルに保存する"""
    if not items:
        logger.warning("保存するデータがありません")
        return

    fieldnames = list(items[0].to_dict().keys())
    with open(output_path, "w", newline="", encoding="utf-8-sig") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        for item in items:
            writer.writerow(item.to_dict())

    logger.info(f"CSV保存完了: {output_path} ({len(items)} 件)")


def save_json(items: list[AuctionItem], output_path: Path) -> None:
    """落札データを JSON ファイルに保存する"""
    if not items:
        logger.warning("保存するデータがありません")
        return

    data = {
        "scraped_at": datetime.now().isoformat(),
        "total_count": len(items),
        "items": [item.to_dict() for item in items],
    }
    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

    logger.info(f"JSON保存完了: {output_path} ({len(items)} 件)")


def print_summary(items: list[AuctionItem]) -> None:
    """スクレイピング結果のサマリーを表示する"""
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
        description="AucFree アンティークコイン落札結果スクレイパー",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
使用例:
  python scraper.py
  python scraper.py --keywords "アンティークコイン" "金貨"
  python scraper.py --max-pages 10 --output results
  python scraper.py --format json
        """,
    )
    parser.add_argument(
        "--keywords",
        nargs="+",
        default=DEFAULT_KEYWORDS,
        help="検索キーワード (複数指定可)",
    )
    parser.add_argument(
        "--max-pages",
        type=int,
        default=3,
        help="1キーワードあたりの最大取得ページ数 (デフォルト: 3)",
    )
    parser.add_argument(
        "--output",
        default="auction_results",
        help="出力ファイル名 (拡張子なし, デフォルト: auction_results)",
    )
    parser.add_argument(
        "--format",
        choices=["csv", "json", "both"],
        default="both",
        help="出力フォーマット (デフォルト: both)",
    )
    parser.add_argument(
        "--delay",
        type=float,
        default=2.0,
        help="リクエスト間の待機秒数 (デフォルト: 2.0)",
    )
    parser.add_argument(
        "--sort",
        choices=["t2", "p1", "p2"],
        default="t2",
        help="並び順 (t2=新着順, p1=価格安い順, p2=価格高い順)",
    )
    parser.add_argument(
        "--verbose",
        action="store_true",
        help="詳細ログを表示する",
    )

    args = parser.parse_args()

    if args.verbose:
        logging.getLogger().setLevel(logging.DEBUG)

    print("=" * 60)
    print("AucFree アンティークコイン落札結果スクレイパー")
    print("=" * 60)
    print(f"検索キーワード: {', '.join(args.keywords)}")
    print(f"最大ページ数  : {args.max_pages}")
    print(f"出力フォーマット: {args.format}")
    print("=" * 60)

    session = requests.Session()
    all_items: list[AuctionItem] = []

    for keyword in args.keywords:
        items = scrape_keyword(
            session,
            keyword,
            max_pages=args.max_pages,
            delay=args.delay,
        )
        all_items.extend(items)

        # キーワード間の待機
        if keyword != args.keywords[-1]:
            wait = args.delay + random.uniform(1.0, 2.0)
            logger.info(f"次のキーワードまで {wait:.1f}秒 待機...")
            time.sleep(wait)

    # 重複除去 (URLが同じもの)
    seen_urls = set()
    unique_items = []
    for item in all_items:
        key = item.item_url or item.title
        if key not in seen_urls:
            seen_urls.add(key)
            unique_items.append(item)

    logger.info(f"重複除去後: {len(unique_items)} 件 (元: {len(all_items)} 件)")

    # 結果を保存
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    output_base = f"{args.output}_{timestamp}"

    if args.format in ("csv", "both"):
        save_csv(unique_items, Path(f"{output_base}.csv"))
    if args.format in ("json", "both"):
        save_json(unique_items, Path(f"{output_base}.json"))

    # サマリー表示
    print_summary(unique_items)


if __name__ == "__main__":
    main()
