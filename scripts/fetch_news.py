import feedparser
import json
import os
import re
from datetime import datetime, timezone
from urllib.parse import urlparse

# Trusted cybersecurity news sources
RSS_FEEDS = {
    "CISA Cybersecurity Advisories":
        "https://www.cisa.gov/cybersecurity-advisories/all.xml",
}

OUTPUT_FILE = "pending-news.json"
MAX_ARTICLES = 50


def clean_text(text):
    """Remove HTML tags and normalize whitespace."""
    text = re.sub(r"<[^>]+>", " ", str(text or ""))
    return re.sub(r"\s+", " ", text).strip()


def load_existing_news():
    """Preserve previously collected articles."""
    if not os.path.exists(OUTPUT_FILE):
        return []

    try:
        with open(OUTPUT_FILE, "r", encoding="utf-8") as file:
            data = json.load(file)
            return data if isinstance(data, list) else []
    except (json.JSONDecodeError, OSError):
        return []


def collect_news():
    articles = load_existing_news()
    existing_links = {
        article.get("url")
        for article in articles
        if isinstance(article, dict)
    }

    new_count = 0

    for source, feed_url in RSS_FEEDS.items():
        print(f"Checking {source}...")

        feed = feedparser.parse(feed_url)

        if feed.bozo:
            print(f"Warning: Feed parsing issue: {feed.bozo_exception}")

        for entry in feed.entries:
            title = clean_text(entry.get("title", ""))
            link = entry.get("link", "").strip()

            if not title or not link:
                continue

            parsed = urlparse(link)

            if parsed.scheme != "https":
                continue

            if parsed.hostname not in ("cisa.gov", "www.cisa.gov"):
                continue

            if link in existing_links:
                continue

            published = entry.get("published", "")

            article = {
                "title": title[:200],
                "summary": clean_text(
                    entry.get("summary", "")
                )[:500],
                "source": source,
                "url": link,
                "published": published,
                "collected_at": datetime.now(
                    timezone.utc
                ).isoformat(),
                "status": "pending"
            }

            articles.append(article)
            existing_links.add(link)
            new_count += 1

    articles = articles[-MAX_ARTICLES:]

    with open(OUTPUT_FILE, "w", encoding="utf-8") as file:
        json.dump(articles, file, indent=2, ensure_ascii=False)

    print(f"New articles collected: {new_count}")
    print(f"Total articles saved: {len(articles)}")


if __name__ == "__main__":
    collect_news()
