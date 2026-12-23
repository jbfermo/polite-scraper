import requests

USER_AGENT = "FlyRankInternship-A9/1.0 (+https://github.com/jbfermo/polite-scraper.git)"
ROBOTS_URL = "https://books.toscrape.com/robots.txt"

response = requests.get(ROBOTS_URL, headers={"User-Agent": USER_AGENT}, timeout=10)

if response.status_code == 404:
    print("no robots file found (HTTP 404)")
else:
    print("HTTP", response.status_code)
    print(response.text)