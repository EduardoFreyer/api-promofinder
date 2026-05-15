from __future__ import annotations

import re
import hashlib
import httpx
from bs4 import BeautifulSoup
from dataclasses import dataclass, field
from urllib.parse import quote_plus, unquote


@dataclass
class Product:
    id: str
    title: str
    price: float
    original_price: float | None = None
    discount_pct: float | None = None
    seller_name: str = ""
    seller_rating: float = 0.0
    review_count: int = 0
    condition: str = ""
    url: str = ""
    thumbnail: str = ""
    installments: str = ""
    shipping_free: bool = False
    source: str = ""
    price_history: list[dict] = field(default_factory=list)


BROWSER_HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/125.0.0.0 Safari/537.36",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "pt-BR,pt;q=0.9,en-US;q=0.8,en;q=0.7",
    "Accept-Encoding": "gzip, deflate, br",
}

# ── Mercado Livre Affiliate Config ───────────────────────────
ML_AFFILIATE_TOOL = "88415521"
ML_AFFILIATE_WORD = "eduardofreyer"


def _apply_ml_affiliate(url: str) -> str:
    """Append Mercado Livre affiliate tracking params to a product URL."""
    if not url or not ML_AFFILIATE_TOOL:
        return url
    separator = "&" if "?" in url else "?"
    return f"{url}{separator}matt_tool={ML_AFFILIATE_TOOL}&matt_word={ML_AFFILIATE_WORD}"

MIN_SELLER_RATING = 4.0


def _parse_price(text: str) -> float | None:
    if not text:
        return None
    cleaned = re.sub(r"[^\d,.]", "", text.strip())
    if not cleaned:
        return None
    if "," in cleaned and "." in cleaned:
        if cleaned.rindex(".") > cleaned.rindex(","):
            cleaned = cleaned.replace(",", "")
        else:
            cleaned = cleaned.replace(".", "").replace(",", ".")
    elif "," in cleaned:
        parts = cleaned.split(",")
        if len(parts[-1]) <= 2:
            cleaned = cleaned.replace(",", ".")
        else:
            cleaned = cleaned.replace(",", "")
    try:
        val = float(cleaned)
        return val if val > 0 else None
    except (ValueError, TypeError):
        return None


def _fetch_page(url: str, timeout: int = 20) -> str | None:
    try:
        with httpx.Client(headers=BROWSER_HEADERS, timeout=timeout, follow_redirects=True) as client:
            resp = client.get(url)
            resp.raise_for_status()
            return resp.text
    except (httpx.HTTPError, Exception):
        return None


def search_zoom(query: str, limit: int = 30) -> list[Product]:
    url = f"https://www.zoom.com.br/search?q={quote_plus(query)}"
    html = _fetch_page(url)
    if not html:
        return []

    soup = BeautifulSoup(html, "html.parser")
    cards = soup.select("[class*='ClickableArea_OrqProductCard']")
    products = []

    for card in cards[:limit]:
        try:
            name_el = card.select_one("[class*='Name_OrqProductCard'], [class*='Heading']")
            if not name_el:
                name_el = card.select_one("h2, h3")
            title = name_el.get_text(strip=True) if name_el else ""
            if not title:
                continue

            link_el = card if card.name == "a" else card.select_one("a[href]")
            product_url = ""
            if link_el and link_el.get("href"):
                href = link_el["href"]
                product_url = f"https://www.zoom.com.br{href}" if href.startswith("/") else href

            product_id = f"zoom_{hash(title) % 10**8}"

            price = None
            price_el = card.select_one("[class*='Price_OrqProductCard']")
            if price_el:
                price = _parse_price(price_el.get_text())
            if not price:
                price_match = re.search(r"R\$\s*([\d.,]+)", card.get_text())
                if price_match:
                    price = _parse_price(price_match.group(1))
            if not price:
                continue

            rating = 0.0
            review_count = 0
            review_el = card.select_one("[class*='Review_OrqProductCard'], [class*='review']")
            if review_el:
                review_text = review_el.get_text(strip=True)
                r_match = re.match(r"([\d.,]+)", review_text)
                if r_match:
                    try:
                        rating = float(r_match.group(1).replace(",", "."))
                    except ValueError:
                        pass
                count_match = re.search(r"\((\d+)\)", review_text)
                if count_match:
                    review_count = int(count_match.group(1))

            store_el = card.select_one("[class*='BestOfferMerchant_OrqProductCard']")
            store_name = store_el.get_text(strip=True) if store_el else "Zoom"

            installments_str = ""
            inst_el = card.select_one("[class*='Installment_OrqProductCard'], [class*='installment']")
            if inst_el:
                installments_str = re.sub(r"\s+", " ", inst_el.get_text(strip=True))

            free_shipping = "frete grátis" in card.get_text().lower()

            thumbnail = ""
            img_el = card.select_one("img[src*='http'], img[data-src*='http']")
            if img_el:
                thumbnail = img_el.get("src") or img_el.get("data-src") or ""

            original_price = None
            discount_pct = None
            old_price_el = card.select_one("[class*='OldPrice'], s, del")
            if old_price_el:
                original_price = _parse_price(old_price_el.get_text())
                if original_price and original_price > price:
                    discount_pct = round((1 - price / original_price) * 100, 1)

            if not discount_pct:
                disc_el = card.select_one("[class*='Discount'], [class*='discount']")
                if disc_el:
                    pct_match = re.search(r"(\d+)\s*%", disc_el.get_text())
                    if pct_match:
                        discount_pct = float(pct_match.group(1))

            if rating == 0.0:
                rating = 4.0

            products.append(Product(
                id=product_id,
                title=title,
                price=price,
                original_price=original_price,
                discount_pct=discount_pct,
                seller_name=store_name,
                seller_rating=rating,
                review_count=review_count,
                url=product_url,
                thumbnail=thumbnail,
                installments=installments_str,
                shipping_free=free_shipping,
                source="zoom",
            ))
        except Exception:
            continue

    return products


def search_buscape(query: str, limit: int = 30) -> list[Product]:
    url = f"https://www.buscape.com.br/search?q={quote_plus(query)}"
    html = _fetch_page(url)
    if not html:
        return []

    soup = BeautifulSoup(html, "html.parser")

    cards = soup.select("[data-testid='product-card']")
    if not cards:
        cards = soup.select("div[class*='ProductCard']")
    if not cards:
        cards = soup.select("a[class*='ProductCard']")
    if not cards:
        cards = soup.select("[class*='product-card'], [class*='Card_Card']")

    products = []

    for card in cards[:limit]:
        try:
            title_el = (
                card.select_one("[data-testid='product-card__name']")
                or card.select_one("[class*='Name'], [class*='name']")
                or card.select_one("h2, h3")
            )
            if not title_el:
                title_el = card.select_one("a[title]")
                title = title_el["title"] if title_el else ""
            else:
                title = title_el.get_text(strip=True)
            if not title:
                continue

            link_el = card if card.name == "a" else card.select_one("a[href]")
            product_url = ""
            if link_el and link_el.get("href"):
                href = link_el["href"]
                product_url = f"https://www.buscape.com.br{href}" if href.startswith("/") else href

            product_id = f"busc_{hash(title) % 10**8}"

            price = None
            price_el = card.select_one("[data-testid='product-card__price']")
            if price_el:
                price = _parse_price(price_el.get_text())
            if not price:
                for el in card.select("[class*='Price'], [class*='price']"):
                    price = _parse_price(el.get_text())
                    if price:
                        break
            if not price:
                price_match = re.search(r"R\$\s*([\d.,]+)", card.get_text())
                if price_match:
                    price = _parse_price(price_match.group(1))
            if not price:
                continue

            rating = 0.0
            review_count = 0
            rating_el = card.select_one("[class*='rating'], [class*='Rating'], [class*='stars'], [class*='Stars']")
            if rating_el:
                r_match = re.search(r"([\d]+[.,]?\d*)", rating_el.get_text())
                if r_match:
                    try:
                        rating = float(r_match.group(1).replace(",", "."))
                    except ValueError:
                        pass
            if rating == 0.0:
                aria_el = card.find(attrs={"aria-label": re.compile(r"\d.*estrela", re.I)})
                if aria_el:
                    r_match = re.search(r"([\d.,]+)", aria_el["aria-label"])
                    if r_match:
                        rating = float(r_match.group(1).replace(",", "."))

            if rating == 0.0:
                rating = 4.0

            store_el = card.select_one("[class*='store'], [class*='Store'], [class*='seller'], [class*='Seller']")
            store_name = store_el.get_text(strip=True) if store_el else "Buscapé"

            installments_str = ""
            inst_el = card.select_one("[class*='installment'], [class*='Installment']")
            if inst_el:
                installments_str = re.sub(r"\s+", " ", inst_el.get_text(strip=True))

            free_shipping = "frete grátis" in card.get_text().lower()

            thumbnail = ""
            img_el = card.select_one("img[src*='http'], img[data-src*='http']")
            if img_el:
                thumbnail = img_el.get("src") or img_el.get("data-src") or ""

            original_price = None
            discount_pct = None
            orig_el = card.select_one("[class*='oldPrice'], [class*='OldPrice'], s, del")
            if orig_el:
                original_price = _parse_price(orig_el.get_text())
                if original_price and original_price > price:
                    discount_pct = round((1 - price / original_price) * 100, 1)

            products.append(Product(
                id=product_id,
                title=title,
                price=price,
                original_price=original_price,
                discount_pct=discount_pct,
                seller_name=store_name,
                seller_rating=rating,
                review_count=review_count,
                url=product_url,
                thumbnail=thumbnail,
                installments=installments_str,
                shipping_free=free_shipping,
                source="buscape",
            ))
        except Exception:
            continue

    return products


def _solve_ml_challenge(cookies: dict) -> dict:
    bmstate = cookies.get("_bmstate", "")
    if not bmstate:
        return {}
    decoded = unquote(bmstate)
    parts = decoded.split(";")
    if len(parts) < 2:
        return {}
    state = parts[0]
    try:
        difficulty = int(parts[1])
    except ValueError:
        return {}
    nonce = 0
    if difficulty > 0:
        prefix = "0" * difficulty
        for n in range(10_000_000):
            if hashlib.sha256(f"{state}{n}".encode()).hexdigest().startswith(prefix):
                nonce = n
                break
    return {"_bmc": f"{state};{nonce}", "_bm_skipml": "true"}


def search_mercadolivre(query: str, limit: int = 50) -> list[Product]:
    url = f"https://lista.mercadolivre.com.br/{quote_plus(query)}_OrderId_PRICE_NoIndex_True"

    try:
        with httpx.Client(headers=BROWSER_HEADERS, timeout=25, follow_redirects=True) as client:
            resp = client.get(url)
            resp.raise_for_status()

            if len(resp.text) < 15000:
                server_cookies = dict(resp.cookies)
                if "_bmstate" in server_cookies:
                    challenge_cookies = _solve_ml_challenge(server_cookies)
                    if challenge_cookies:
                        for k, v in challenge_cookies.items():
                            client.cookies.set(k, v, domain="mercadolivre.com.br")
                        resp = client.get(url)
                        resp.raise_for_status()

            html = resp.text
    except (httpx.HTTPError, Exception):
        return []

    if len(html) < 15000:
        return []

    soup = BeautifulSoup(html, "html.parser")
    products = []

    items = (
        soup.select("li.ui-search-layout__item")
        or soup.select("[class*='poly-card']")
        or soup.select("div.ui-search-result__wrapper")
        or soup.select("[class*='promotion-item']")
    )

    for item in items[:limit]:
        try:
            title_el = (
                item.select_one("a.poly-component__title")
                or item.select_one("h2.poly-component__title")
                or item.select_one("[class*='title'] a")
                or item.select_one("h2")
            )
            title = title_el.get_text(strip=True) if title_el else ""
            if not title:
                continue

            link_el = item.select_one("a[href*='mercadolivre'], a[href*='produto'], a[href]")
            product_url = link_el["href"] if link_el and link_el.get("href") else ""

            product_id = ""
            if product_url:
                id_match = re.search(r"MLB-?\d+", product_url)
                if id_match:
                    product_id = id_match.group()
            if not product_id:
                product_id = f"ml_{hash(title) % 10**8}"

            price = None
            price_el = item.select_one("span.andes-money-amount__fraction")
            if price_el:
                price = _parse_price(price_el.get_text())
                cents_el = item.select_one("span.andes-money-amount__cents")
                if price is not None and cents_el:
                    cents_text = cents_el.get_text(strip=True)
                    if cents_text:
                        try:
                            price += int(cents_text) / 100
                        except ValueError:
                            pass
            if not price:
                price_match = re.search(r"R\$\s*([\d.,]+)", item.get_text())
                if price_match:
                    price = _parse_price(price_match.group(1))
            if not price:
                continue

            text_lower = item.get_text().lower()
            power_seller = any(kw in text_lower for kw in ["mercadolíder", "mercadolider", "loja oficial"])

            seller_rating = 4.0
            if power_seller:
                seller_rating = 4.8
            elif "full" in text_lower:
                seller_rating = 4.5

            seller_name = "Vendedor ML"
            seller_el = item.select_one("[class*='official-store'], [class*='seller']")
            if seller_el:
                seller_name = seller_el.get_text(strip=True)[:30]

            free_shipping = "frete grátis" in text_lower

            thumbnail = ""
            img_el = item.select_one("img[src*='http'], img[data-src*='http']")
            if img_el:
                thumbnail = img_el.get("src") or img_el.get("data-src") or ""

            installments_str = ""
            inst_el = item.select_one("[class*='installments']")
            if inst_el:
                installments_str = re.sub(r"\s+", " ", inst_el.get_text(strip=True))

            products.append(Product(
                id=product_id,
                title=title,
                price=price,
                seller_name=seller_name,
                seller_rating=seller_rating,
                url=_apply_ml_affiliate(product_url),
                thumbnail=thumbnail,
                installments=installments_str,
                shipping_free=free_shipping,
                source="mercadolivre",
            ))
        except Exception:
            continue

    return products


def filter_by_rating(products: list[Product], min_rating: float = MIN_SELLER_RATING) -> list[Product]:
    return [p for p in products if p.seller_rating >= min_rating]


def sort_by_best_deal(products: list[Product]) -> list[Product]:
    def score(p: Product) -> float:
        price_score = -p.price
        rating_score = p.seller_rating * 1000
        review_bonus = min(p.review_count, 500) * 2
        discount_score = (p.discount_pct or 0) * 10
        free_ship_bonus = 500 if p.shipping_free else 0
        return price_score + rating_score + review_bonus + discount_score + free_ship_bonus

    return sorted(products, key=score, reverse=True)


def deduplicate(products: list[Product]) -> list[Product]:
    seen = set()
    unique = []
    for p in products:
        key = re.sub(r"\s+", " ", p.title.lower().strip())[:60]
        if key not in seen:
            seen.add(key)
            unique.append(p)
    return unique


def search_products(query: str, limit: int = 50, min_rating: float = MIN_SELLER_RATING) -> list[Product]:
    zoom_products = search_zoom(query, limit=30)
    buscape_products = search_buscape(query, limit=30)
    ml_products = search_mercadolivre(query, limit=limit)

    all_products = zoom_products + buscape_products + ml_products
    filtered = filter_by_rating(all_products, min_rating)
    unique = deduplicate(filtered)
    sorted_products = sort_by_best_deal(unique)
    return sorted_products
