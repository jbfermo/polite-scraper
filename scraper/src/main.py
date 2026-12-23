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
        return data.decode("utf-8")

    time.sleep(DELAY)  # only real requests wait
    response = requests.get(url, headers={"User-Agent": USER_AGENT}, timeout=10)
    if response.status_code != 200:
        raise SystemExit(f"Fetch failed: HTTP {response.status_code} for {url}")

    CACHE.mkdir(exist_ok=True)
    path.write_bytes(response.content)
    print(f"FETCH {cache_name} ({len(response.content)} bytes)")
    return response.content.decode("utf-8")


def discover():
    books = {}  # book URL -> catalogue page it came from (removes duplicates)
    page_url, pages, discovered = START_URL, 0, 0

    while page_url and pages < MAX_PAGES:
        soup = BeautifulSoup(fetch(page_url, f"catalogue-page-{pages + 1}.html"), "html.parser")
        pages += 1

        for link in soup.select("article.product_pod h3 a"):
            discovered += 1
            books.setdefault(urljoin(page_url, link["href"]), page_url)

        next_link = soup.select_one("li.next a")
        page_url = urljoin(page_url, next_link["href"]) if next_link else None

    print(f"catalogue_pages={pages} discovered={discovered} unique_urls={len(books)}")
    return books


discover()