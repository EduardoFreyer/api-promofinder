"""Test ML ofertas page structure and ML API."""
import httpx
from urllib.parse import quote_plus
from bs4 import BeautifulSoup

QUERY = "fone bluetooth"

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/136.0.0.0 Safari/537.36",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8",
    "Accept-Language": "pt-BR,pt;q=0.9,en-US;q=0.8,en;q=0.7",
    "Accept-Encoding": "gzip, deflate, br",
    "Sec-Ch-Ua": '"Chromium";v="136", "Google Chrome";v="136", "Not.A/Brand";v="99"',
    "Sec-Ch-Ua-Mobile": "?0",
    "Sec-Ch-Ua-Platform": '"Windows"',
    "Sec-Fetch-Dest": "document",
    "Sec-Fetch-Mode": "navigate",
    "Sec-Fetch-Site": "none",
    "Sec-Fetch-User": "?1",
    "Upgrade-Insecure-Requests": "1",
}

# === Test ofertas page ===
print("=" * 60)
print("ML OFERTAS PAGE")
print("=" * 60)

url = f"https://www.mercadolivre.com.br/ofertas?q={quote_plus(QUERY)}"
with httpx.Client(headers=HEADERS, timeout=25, follow_redirects=True) as client:
    resp = client.get(url)
    html = resp.text
    print(f"HTML length: {len(html)}")
    
    soup = BeautifulSoup(html, "html.parser")
    
    # Find all relevant classes
    classes = set()
    for tag in soup.find_all(attrs={"class": True}):
        for c in tag.get("class", []):
            cl = c.lower()
            if any(kw in cl for kw in ["card", "product", "item", "promo", "deal", "offer", "poly", "result"]):
                classes.add(c)
    print(f"\nRelevant classes ({len(classes)}):")
    for c in sorted(classes)[:40]:
        count = len(soup.select(f".{c}"))
        print(f"  - {c} ({count})")

    # Try different selectors
    selectors = [
        "li.ui-search-layout__item",
        "[class*='poly-card']",
        "div.ui-search-result__wrapper",
        "[class*='promotion-item']",
        "[class*='deal']",
        "[class*='offer']",
        "div.andes-card",
        "[class*='poly-component']",
        "div[class*='promotion']",
        "section[class*='promotion']",
        "ol > li",
        ".promotion-item",
        "[class*='items_container'] > *",
    ]
    
    print(f"\nSelector results:")
    for sel in selectors:
        try:
            items = soup.select(sel)
            if items:
                print(f"  ✓ {sel}: {len(items)}")
        except Exception:
            pass

    # Try the ML public API
    print("\n" + "=" * 60)
    print("ML PUBLIC API (sites/MLB/search)")
    print("=" * 60)
    
    api_url = f"https://api.mercadolibre.com/sites/MLB/search?q={quote_plus(QUERY)}&limit=20"
    try:
        resp = httpx.get(api_url, timeout=15)
        data = resp.json()
        results = data.get("results", [])
        print(f"Status: {resp.status_code}")
        print(f"Total results: {data.get('paging', {}).get('total', 'N/A')}")
        print(f"Results returned: {len(results)}")
        
        if results:
            for item in results[:3]:
                print(f"\n  Title: {item.get('title', '')[:60]}")
                print(f"  Price: R$ {item.get('price', 0):.2f}")
                print(f"  Link: {item.get('permalink', '')[:80]}")
                print(f"  Thumbnail: {item.get('thumbnail', '')[:60]}")
                print(f"  Condition: {item.get('condition', '')}")
                print(f"  Seller: {item.get('seller', {}).get('nickname', '')}")
                shipping = item.get("shipping", {})
                print(f"  Free shipping: {shipping.get('free_shipping', False)}")
    except Exception as e:
        print(f"ERROR: {e}")
