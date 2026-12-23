# Polite scraper

## Run it (Python 3.10+)
```
git clone https://github.com/jbfermo/polite-scraper
cd polite-scraper
pip install -r requirements.txt
python src/main.py
```
Results are written to `output/`. To test a broken page: `python src/main.py --test-broken`

## Target classification
- Site: https://books.toscrape.com, a sandbox built for scraping practice.
- Why: to practise building a scraping pipeline.
- Scope: the first 3 catalogue pages only (60 books).
- Data: title, URL, price, availability, rating, description, source page, fetch time.
- Why appropriate: the site exists for this exercise, and I collect very little.
- robots.txt result: no robots file found (HTTP 404). A missing file is not permission; my permission is that the site says it is built for scraping practice.

I will not reuse this code on another site without checking its rules and terms first.

## Record schema
| Field | Type | Required |
|---|---|---|
| title, price_text, availability_text | string | yes |
| product_url, source_page | https URL | yes |
| price_gbp | number above 0 | yes |
| rating_text | One to Five | yes |
| description | string or null | no |
| fetched_at | datetime | yes |

## Politeness rules
Identifying user-agent, 10 s timeout, at least 500 ms between real requests,
status check, local cache, one retry for timeouts, connection errors and 5xx only.

## Sample run report (with --test-broken)
```json
{
  "start_time": "2026-12-23T10:32:46Z",
  "duration_seconds": 1.92,
  "pages_fetched": 0,
  "cache_hits": 63,
  "valid_records": 60,
  "invalid_records": 0,
  "failed_pages": 1,
  "failures": [
    {"url": "https://books.toscrape.com/catalogue/made-up-book_0/index.html", "reason": "HTTP 404"}
  ]
}
```

## Limitation
The cache never expires. Delete `cache/` to get fresh prices.

## Why no browser
The data is already in the HTML the server sends, so a browser would only add cost.

## Ethics
This is labeled polite scraper because no scraping takes place unless the rules, terms, or conditions make it clear that scraping is allowed. There is also no code for cracking login information, admin  information, sql injection, or other forms  of getting ahold of sensitive authentication information. The scraper only collects what is necessary for a specific task.