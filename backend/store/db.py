import os
import psycopg2
import psycopg2.extras
from contextlib import contextmanager

DB_URL = os.getenv("DB_URL")

@contextmanager
def get_db():
    conn = psycopg2.connect(DB_URL)
    try:
        yield conn
    finally:
        conn.close()

# --- embedding cache helpers ---

def fetch_cached_vectors(hashes: list[str]) -> dict[str, list[float]]:
    if not hashes: return {}
    q = "select hash, embedding from vectors_cache where hash = any(%s)"
    with get_db() as conn, conn.cursor() as cur:
        cur.execute(q, (hashes,))
        rows = cur.fetchall()
    return {h: row_to_vec(e) for (h, e) in rows}


def save_cached_vectors(items: list[tuple[str, list[float]]]):
    if not items: return
    q = "insert into vectors_cache(hash, embedding) values (%s,%s) on conflict (hash) do nothing"
    with get_db() as conn, conn.cursor() as cur:
        cur.executemany(q, [(h, psycopg2.extras.Json(v)) for (h, v) in items])
        conn.commit()


def row_to_vec(j):
    # jsonb -> python list[float]
    return [float(x) for x in j]
