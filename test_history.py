import httpx
from bs4 import BeautifulSoup
import re

url = "https://www.buscape.com.br/celular/smartphone-apple-iphone-15-128gb"
headers = {"User-Agent": "Mozilla/5.0"}
resp = httpx.get(url, headers=headers)
html = resp.text
print("Length:", len(html))
if "priceHistory" in html or "history" in html:
    print("Found history keyword in HTML")
else:
    print("No history keyword in HTML")
