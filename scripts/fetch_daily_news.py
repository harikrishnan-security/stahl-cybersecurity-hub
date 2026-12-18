#!/usr/bin/env python3
"""Fetch public RSS headlines, merge with previous news.json, keep newest 300."""
import json
import re
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from html import unescape
from pathlib import Path

FEEDS = [
    ('The Hacker News', 'https://feeds.feedburner.com/TheHackersNews'),
    ('BleepingComputer', 'https://www.bleepingcomputer.com/feed/'),
    ('CISA Cybersecurity Advisories', 'https://www.cisa.gov/cybersecurity-advisories/all.xml'),
]
OUTPUT = Path(__file__).resolve().parents[1] / 'news.json'
LIMIT = 300

def clean(s):
    return re.sub(r'\s+', ' ', unescape(re.sub(r'<[^>]+>', ' ', s or ''))).strip()

def timestamp(s):
    try:
        d = parsedate_to_datetime(s)
    except (ValueError, TypeError):
        try:
            d = datetime.fromisoformat((s or '').replace('Z', '+00:00'))
        except ValueError:
            return datetime.min.replace(tzinfo=timezone.utc)
    return d.replace(tzinfo=timezone.utc) if d.tzinfo is None else d.astimezone(timezone.utc)

def fetch(source, url):
    req = urllib.request.Request(url, headers={'User-Agent': 'STAHL-Cybersecurity-News/1.0 (public RSS reader)'})
    with urllib.request.urlopen(req, timeout=25) as response:
        root = ET.fromstring(response.read())
    items = []
    for entry in root.findall('.//item'):
        title = clean(entry.findtext('title'))
        link = (entry.findtext('link') or '').strip()
        summary = clean(entry.findtext('description'))[:450]
        date = entry.findtext('pubDate') or ''
        if title and link.startswith(('https://', 'http://')):
            items.append(dict(title=title, summary=summary, source=source, url=link,
                              published=timestamp(date).isoformat() if date else ''))
    return items

def main():
    try:
        old = json.loads(OUTPUT.read_text(encoding='utf-8')) if OUTPUT.exists() else []
        if not isinstance(old, list):
            old = []
    except (ValueError, OSError):
        old = []
    fresh = []
    for source, url in FEEDS:
        try:
            entries = fetch(source, url)
            print(f'{source}: {len(entries)} headlines')
            fresh.extend(entries)
        except Exception as exc:
            print(f'WARNING {source}: {exc}')
    if not fresh:
        print('No feeds succeeded; preserving existing news.json')
        return
    merged = {}
    for item in old + fresh:
        if isinstance(item, dict) and item.get('url'):
            merged[item['url'].strip().rstrip('/')] = item
    result = sorted(merged.values(), key=lambda x: timestamp(x.get('published')), reverse=True)[:LIMIT]
    OUTPUT.write_text(json.dumps(result, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')
    print(f'Saved {len(result)} unique headlines')

if __name__ == '__main__':
    main()
