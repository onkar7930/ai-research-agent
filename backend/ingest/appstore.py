import requests
from bs4 import BeautifulSoup
import psycopg2.extras
from backend.store.db import get_db

def fetch_appstore_reviews(session_id: str, app_id: str, country="us", limit=200):
    url = f"https://itunes.apple.com/{country}/rss/customerreviews/id={app_id}/xml"
    r = requests.get(url, timeout=30)
    r.raise_for_status()
    soup = BeautifulSoup(r.text, "lxml-xml")
    entries = soup.find_all("entry")
    rows = []
    for e in entries:
        content = (e.find("content").text if e.find("content") else "").strip()
        title = (e.find("title").text if e.find("title") else "").strip()
        link = e.find("link")["href"] if e.find("link") else None
        updated = e.find("updated").text if e.find("updated") else None
        text = (title + "\n\n" + content).strip()
        if not text: continue
        rows.append((session_id, link, "appstore", text, {"updated": updated}))
        if len(rows) >= limit: break
    _bulk_insert_documents(rows)


def _bulk_insert_documents(rows):
    if not rows: return
    q = """
    insert into documents(session_id, url, source, text, meta)
    values (%s,%s,%s,%s,%s)
    """
    with get_db() as conn, conn.cursor() as cur:
        cur.executemany(q, [(sid, url, src, txt, psycopg2.extras.Json(meta)) for (sid, url, src, txt, meta) in rows])
        conn.commit()
