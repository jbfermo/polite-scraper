from pathlib import Path

import requests

USER_AGENT = "FlyRankInternship-A9/1.0 (+https://github.com/jbfermo/polite-scraper.git)"
START_URL = "https://books.toscrape.com/catalogue/page-1.html"
CACHE = Path(__file__).resolve().parent.parent / "cache"

def fetch(url, cache_name):
    path = CACHE / cache_name
    if path.exists():
        data = path.read_bytes()
        print(f"CACHE HIT {cache_name} ({len(data)} bytes)")
        return data.decode("utf-8")

    response = requests.get(url, headers={"User-Agent": USER_AGENT}, timeout=10)
    if response.status_code != 200:
        raise SystemExit(f"Fetch failed: HTTP {response.status_code} for {url}")

    CACHE.mkdir(exist_ok=True)
    path.write_bytes(response.content)
    print(f"FETCH {cache_name} ({len(response.content)} bytes)")
    return response.content.decode("utf-8")


fetch(START_URL, "catalogue-page-1.html")