import json
from datetime import datetime, timezone

import time
from pathlib import Path
from urllib.parse import urljoin

import requests
from bs4 import BeautifulSoup

USER_AGENT = "FlyRankInternship-A9/1.0 (+https://github.com/jbfermo/polite-scraper.git)"
START_URL = "https://books.toscrape.com/catalogue/page-1.html"
CACHE = Path(__file__).resolve().parent.parent / "cache"
MAX_PAGES = 3
DELAY = 0.5

def fetch(url, cache_name):
    path = CACHE / cache_name
    if path.exists():
        data = path.read_bytes()
        print(f"CACHE HIT {cache_name} ({len(data)} bytes)")
    else:
        time.sleep(DELAY)  # only real requests wait
        response = requests.get(url, headers={"User-Agent": USER_AGENT}, timeout=10)
        if response.status_code != 200:
            raise SystemExit(f"Fetch failed: HTTP {response.status_code} for {url}")
        data = response.content
        CACHE.mkdir(exist_ok=True)
        path.write_bytes(data)
        print(f"FETCH {cache_name} ({len(data)} bytes)")

    fetched = datetime.fromtimestamp(path.stat().st_mtime, timezone.utc)
    return data.decode("utf-8"), fetched.strftime("%Y-%m-%dT%H:%M:%SZ")


def discover():
    books = {}  # book URL -> catalogue page it came from (removes duplicates)
    page_url, pages, discovered = START_URL, 0, 0

    while page_url and pages < MAX_PAGES:
        html, _ = fetch(page_url, f"catalogue-page-{pages + 1}.html")
        soup = BeautifulSoup(html, "html.parser")
        pages += 1

        for link in soup.select("article.product_pod h3 a"):
            discovered += 1
            books.setdefault(urljoin(page_url, link["href"]), page_url)

        next_link = soup.select_one("li.next a")
        page_url = urljoin(page_url, next_link["href"]) if next_link else None

    print(f"catalogue_pages={pages} discovered={discovered} unique_urls={len(books)}")
    return books


def text_of(node):
    return " ".join(node.get_text().split()) if node else None


def extract(url, source_page):
    slug = url.split("/")[-2]
    html, fetched_at = fetch(url, f"book-{slug}.html")
    soup = BeautifulSoup(html, "html.parser")
    main = soup.select_one("article.product_page div.product_main")
    stars = main.select_one("p.star-rating")

    return {
        "title": text_of(main.select_one("h1")),
        "product_url": url,
        "price_text": text_of(main.select_one("p.price_color")),
        "availability_text": text_of(main.select_one("p.availability")),
        "rating_text": stars["class"][1] if stars else None,
        "description": text_of(soup.select_one("#product_description + p")),
        "source_page": source_page,
        "fetched_at": fetched_at,
    }


records = [extract(url, source) for url, source in discover().items()]
print(json.dumps(records[0], indent=2, ensure_ascii=False))
print(f"detail_pages={len(records)}")