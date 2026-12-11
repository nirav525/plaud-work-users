"""Collect public App Store reviews for AI note-taker apps.

Source: Apple's public customer-reviews RSS feed (most recent reviews, up to
10 pages x 50 per app per country). No login, no scraping of web pages.

Usage: python3 collect_reviews.py            -> writes data/raw/appstore_reviews.csv
"""
import csv
import json
import time
import urllib.request
from pathlib import Path

APPS = {
    "Plaud": 6450364080,
    "Otter": 1276437113,
    "Granola": 6739429409,
    "Fireflies": 6463164203,
    "Read AI": 6575345796,
    "Notta": 1480649572,
}
COUNTRIES = ["us", "gb", "ca", "au"]
FEED = "https://itunes.apple.com/{cc}/rss/customerreviews/page={page}/id={app_id}/sortby=mostrecent/json"
OUT = Path(__file__).parent / "data" / "raw" / "appstore_reviews.csv"


def fetch(url):
    req = urllib.request.Request(url, headers={"User-Agent": "review-research-script"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)


def main():
    rows, seen = [], set()
    for app, app_id in APPS.items():
        for cc in COUNTRIES:
            for page in range(1, 11):
                try:
                    data = fetch(FEED.format(cc=cc, page=page, app_id=app_id))
                except Exception as e:  # feed ends or rate-limits: move on
                    print(f"{app} {cc} p{page}: {e}")
                    break
                entries = data.get("feed", {}).get("entry", [])
                if isinstance(entries, dict):
                    entries = [entries]
                entries = [e for e in entries if "im:rating" in e]
                if not entries:
                    break
                for e in entries:
                    rid = e["id"]["label"]
                    if rid in seen:
                        continue
                    seen.add(rid)
                    rows.append({
                        "review_id": rid,
                        "app": app,
                        "country": cc,
                        "date": e.get("updated", {}).get("label", "")[:10],
                        "rating": e["im:rating"]["label"],
                        "version": e.get("im:version", {}).get("label", ""),
                        "title": e["title"]["label"],
                        "text": e["content"]["label"],
                    })
                time.sleep(0.4)
        print(app, sum(r["app"] == app for r in rows))
    OUT.parent.mkdir(parents=True, exist_ok=True)
    with OUT.open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    print(f"wrote {len(rows)} reviews to {OUT}")


if __name__ == "__main__":
    main()
