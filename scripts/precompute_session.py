from backend.store.db import get_db
from backend.prep.clean import normalize_text, chunk_text
from backend.nlp.embed import embed_texts
from backend.nlp.cluster import build_painpoint_insights


def embed_session(session_id: str):
    # get docs
    with get_db() as conn, conn.cursor() as cur:
        cur.execute("select id, text from documents where session_id=%s", (session_id,))
        docs = cur.fetchall()

    rows = []
    for doc_id, text in docs:
        text = normalize_text(text or "")
        chunks = chunk_text(text)
        if not chunks: continue
        vecs = embed_texts(chunks)
        for i, (c, v) in enumerate(zip(chunks, vecs)):
            rows.append((doc_id, i, v, c))

    if rows:
        q = "insert into vectors(doc_id, chunk_id, embedding, text) values (%s,%s,%s,%s) on conflict do nothing"
        with get_db() as conn, conn.cursor() as cur:
            cur.executemany(q, rows)
            conn.commit()

    # compute insights (pain points)
    build_painpoint_insights(session_id)


if __name__ == "__main__":
    import sys
    embed_session(sys.argv[1])
