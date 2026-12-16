#!/usr/bin/env python3
"""Daily public cybersecurity RSS headline aggregator. Only public headlines, no full-text republication."""
import json, re, html, calendar
from pathlib import Path
from datetime import datetime, timezone
from urllib.parse import urlparse, urlunparse
import feedparser

FEEDS = {
    'The Hacker News': ('https://thehackernews.com/feeds/posts/default?alt=rss', {'thehackernews.com'}),
    'BleepingComputer': ('https://www.bleepingcomputer.com/feed/', {'bleepingcomputer.com'}),
    'CISA': ('https://www.cisa.gov/cybersecurity-advisories/all.xml', {'cisa.gov'}),
}
OUT=Path('news.json')

def text(value, limit):
    return re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]*>', ' ', str(value or '')))).strip()[:limit]

def valid_link(url, domains):
    p=urlparse(url.strip())
    host=(p.hostname or '').lower()
    if p.scheme not in ('http','https') or not any(host==d or host=='www.'+d for d in domains):return None
    return urlunparse(('https',p.netloc,p.path,p.params,p.query,''))

def main():
    found=[]; successful=0
    for source,(url,domains) in FEEDS.items():
        try:
            feed=feedparser.parse(url,request_headers={'User-Agent':'STAHL-Cybersecurity-News-Reader/1.0'})
            if not feed.entries:
                print(source,'returned no entries');continue
            successful+=1
            for entry in feed.entries[:18]:
                link=valid_link(entry.get('link',''),domains)
                title=text(entry.get('title',''),180)
                if not link or not title:continue
                stamp=entry.get('published_parsed') or entry.get('updated_parsed')
                dt=datetime.fromtimestamp(calendar.timegm(stamp),timezone.utc) if stamp else datetime.now(timezone.utc)
                found.append({'title':title,'summary':text(entry.get('summary',''),240),'source':source,'url':link,'published':dt.isoformat()})
            print(source,'items:',len(feed.entries))
        except Exception as e:print(source,'failed:',e)
    if successful==0:
        print('No feeds succeeded; preserving previous news.json');return
    # Preserve previous valid headlines when a provider is temporarily unavailable.
    if OUT.exists():
        try:
            old=json.loads(OUT.read_text(encoding='utf-8'))
            if isinstance(old,list):
                for a in old:
                    if isinstance(a,dict) and a.get('source') in FEEDS and valid_link(a.get('url',''),FEEDS[a['source']][1]):found.append(a)
        except (ValueError,OSError):pass
    unique={}
    for a in found:
        if a['url'] not in unique:unique[a['url']]=a
    items=sorted(unique.values(),key=lambda x:x.get('published',''),reverse=True)[:10]
    OUT.write_text(json.dumps(items,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print('Saved',len(items),'headlines')

if __name__=='__main__':main()
