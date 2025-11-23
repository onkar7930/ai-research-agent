import time, requests
from bs4 import BeautifulSoup
import psycopg2.extras
from urllib.parse import urljoin
from backend.store.db import get_db

HEADERS = {"User-Agent": "research-agent/0.1"}


def fetch_rss_or_page(session_id: str, urls: list[str], sleep_sec=1.5):
    rows = []
    for url in urls:
        try:
            html = requests.get(url, headers=HEADERS, timeout=30).text
            soup = BeautifulSoup(html, "lxml")
            # try RSS-like items first
            items = soup.select("item")
            if items:
                for it in items[:20]:
                    title = (it.find("title").text if it.find("title") else "").strip()
                    desc = (it.find("description").text if it.find("description") else "").strip()
                    link_tag = it.find("link")
                    link = link_tag.text if link_tag else url
                    text = (title + "\n\n" + desc).strip()
                    if text:
                        rows.append((session_id, link, "web", text, {}))
                continue
            # fallback: scrape article cards/sections
            for art in soup.select("article, .post, .changelog, .entry")[:10]:
                title = art.find(["h1","h2","h3"]).get_text(strip=True) if art.find(["h1","h2","h3"]) else ""
                body = art.get_text(" ", strip=True)
                link = art.find("a")["href"] if art.find("a") else url
                link = urljoin(url, link)
                text = (title + "\n\n" + body).strip()
                if text:
                    rows.append((session_id, link, "web", text, {}))
            time.sleep(sleep_sec)
        except Exception:
            continue
    _bulk_insert_documents(rows)


def _bulk_insert_documents(rows):
    if not rows: return
    q = """
    insert into documents(session_id, url, source, text, meta)
    values (%s,%s,%s,%s,%s)
    """
    with get_db() as conn, conn.cursor() as cur:
        cur.executemany(q, rows)
        conn.commit()
