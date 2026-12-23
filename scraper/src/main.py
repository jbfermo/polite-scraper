import json
import re
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urljoin

import requests
from bs4 import BeautifulSoup
from pydantic import BaseModel, Field, ValidationError

USER_AGENT = "FlyRankInternship-A9/1.0 (+https://github.com/jbfermo/polite-scraper.git)"
START_URL = "https://books.toscrape.com/catalogue/page-1.html"
FAKE_URL = "https://books.toscrape.com/catalogue/made-up-book_0/index.html"
ROOT = Path(__file__).resolve().parent.parent
CACHE = ROOT / "cache"
OUTPUT = ROOT / "output"
MAX_PAGES = 3
DELAY = 0.5

stats = {"pages_fetched": 0, "cache_hits": 0}
failures = []

class Book(BaseModel):
    title: str = Field(min_length=1)
    product_url: str = Field(pattern=r"^https://")
    price_text: str
    price_gbp: float = Field(gt=0)
    availability_text: str = Field(min_length=1)
    rating_text: str = Field(pattern=r"^(One|Two|Three|Four|Five)$")
    description: str | None = None
    source_page: str = Field(pattern=r"^https://")
    fetched_at: datetime

def download(url):
    """Try once, and once more only for a timeout, connection error or 5xx."""
    for attempt in (1, 2):
        time.sleep(DELAY if attempt == 1 else 2)
        try:
            response = requests.get(url, headers={"User-Agent": USER_AGENT}, timeout=10)
        except (requests.Timeout, requests.ConnectionError) as error:
            problem = type(error).__name__
        else:
            if response.status_code == 200:
                return response.content
            problem = f"HTTP {response.status_code}"
            if response.status_code < 500:  # 403, 404: do not retry
                break
    raise RuntimeError(problem)

def fetch(url, cache_name):
    path = CACHE / cache_name
    if path.exists():
        data = path.read_bytes()
        stats["cache_hits"] += 1
        print(f"CACHE HIT {cache_name} ({len(data)} bytes)")
    else:
        data = download(url)
        CACHE.mkdir(exist_ok=True)
        path.write_bytes(data)
        stats["pages_fetched"] += 1
        print(f"FETCH {cache_name} ({len(data)} bytes)")

    fetched = datetime.fromtimestamp(path.stat().st_mtime, timezone.utc)
    return data.decode("utf-8"), fetched.strftime("%Y-%m-%dT%H:%M:%SZ")

def fail(url, error):
    failures.append({"url": url, "reason": str(error)})
    print(f"FAILED {url}: {error}")

def discover():
    books = {}  # book URL -> catalogue page it came from (removes duplicates)
    page_url, pages, discovered = START_URL, 0, 0

    while page_url and pages < MAX_PAGES:
        try:
            html, _ = fetch(page_url, f"catalogue-page-{pages + 1}.html")
        except Exception as error:
            fail(page_url, error)
            break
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

def price_to_gbp(price_text):
    match = re.fullmatch(r"£(\d+(?:\.\d{1,2})?)", price_text or "")
    return float(match.group(1)) if match else None


def write_json(name, data):
    OUTPUT.mkdir(exist_ok=True)
    text = json.dumps(data, indent=2, ensure_ascii=False)
    (OUTPUT / name).write_text(text, encoding="utf-8")

start_time = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
clock = time.monotonic()

found = discover()
if "--test-broken" in sys.argv:
    found[FAKE_URL] = "manual-test"

books, errors = {}, []
for url, source in found.items():
    try:
        raw = extract(url, source)
    except Exception as error:  # one bad page is logged and skipped
        fail(url, error)
        continue
    try:
        book = Book(**raw, price_gbp=price_to_gbp(raw["price_text"]))
        books[url] = book.model_dump(mode="json")
    except ValidationError as error:
        errors.append({"record": raw, "reason": str(error)})

if books:  # a totally failed run must not wipe good data
    write_json("books.json", list(books.values()))
write_json("errors.json", errors)

report = {
    "start_time": start_time,
    "duration_seconds": round(time.monotonic() - clock, 2),
    **stats,
    "valid_records": len(books),
    "invalid_records": len(errors),
    "failed_pages": len(failures),
    "failures": failures,
}
write_json("run-report.json", report)
print(json.dumps(report, indent=2))