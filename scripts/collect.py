import json
import re
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timezone, timedelta

KST = timezone(timedelta(hours=9))
BLOG_RSS = "https://rss.blog.naver.com/oryangfarm.xml"
YT_URL = "https://www.youtube.com/@oryangfarm/videos"
OUT_PATH = "data/feed.json"


def fetch_text(url: str) -> str:
    req = urllib.request.Request(
        url,
        headers={"User-Agent": "Mozilla/5.0 (compatible; OryangFarmBot/1.0)"},
    )
    with urllib.request.urlopen(req, timeout=15) as resp:
        return resp.read().decode("utf-8", errors="replace")


def collect_naver_blog():
    items = []
    try:
        xml_text = fetch_text(BLOG_RSS)
        root = ET.fromstring(xml_text)
        for item in root.findall("./channel/item")[:4]:
            title = (item.findtext("title") or "").strip()
            link = (item.findtext("link") or "").strip()
            desc = re.sub(r"<[^>]+>", "", item.findtext("description") or "").strip()
            desc = (desc[:70] + "…") if len(desc) > 70 else desc
            if title and link:
                items.append({
                    "date": "네이버 블로그",
                    "title": title,
                    "desc": desc or "오량농원 네이버 블로그 새 글입니다.",
                    "url": link,
                })
    except Exception as exc:
        print("Blog RSS skip:", exc)
    return items


def collect_youtube():
    items = []
    try:
        html = fetch_text(YT_URL)
        m = re.search(r'"channelId":"(UC[^"]+)"', html)
        if not m:
            return items
        yt_rss = f"https://www.youtube.com/feeds/videos.xml?channel_id={m.group(1)}"
        xml_text = fetch_text(yt_rss)
        root = ET.fromstring(xml_text)
        ns = {"atom": "http://www.w3.org/2005/Atom"}
        for entry in root.findall("atom:entry", ns)[:2]:
            title = (entry.findtext("atom:title", default="", namespaces=ns) or "").strip()
            link_el = entry.find("atom:link", ns)
            link = link_el.attrib.get("href", "") if link_el is not None else ""
            if title and link:
                items.append({
                    "date": "유튜브",
                    "title": title,
                    "desc": "오량농원 유튜브 현장 영상입니다.",
                    "url": link,
                })
    except Exception as exc:
        print("YouTube skip:", exc)
    return items


def main():
    combined = collect_naver_blog() + collect_youtube()
    if combined:
        payload = {
            "updated_at": datetime.now(KST).strftime("%Y-%m-%d %H:%M KST"),
            "items": combined[:4],
        }
        with open(OUT_PATH, "w", encoding="utf-8") as f:
            json.dump(payload, f, ensure_ascii=False, indent=2)
        print(f"Saved {len(payload['items'])} items.")
    else:
        print("No new feed items; keeping existing data/feed.json.")


if __name__ == "__main__":
    main()
