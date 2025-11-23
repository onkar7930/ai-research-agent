import math
from typing import List, Tuple
from backend.store.db import get_db, row_to_vec
from backend.nlp.embed import embed_texts


def _cosine(a: List[float], b: List[float]) -> float:
    dot = sum(x*y for x, y in zip(a, b))
    na = math.sqrt(sum(x*x for x in a))
    nb = math.sqrt(sum(y*y for y in b))
    if na == 0 or nb == 0: return 0.0
    return dot / (na * nb)


def retrieve(session_id: str, query: str, k=12) -> List[Tuple[float, str, str]]:
    qvec = embed_texts([query])[0]
    with get_db() as conn, conn.cursor() as cur:
        cur.execute("""
            select v.text, d.url, v.embedding
            from vectors v
            join documents d on d.id = v.doc_id
            where d.session_id = %s
        """, (session_id,))
        rows = cur.fetchall()
    scored = []
    for text, url, emb in rows:
        embv = [float(x) for x in emb]
        scored.append((_cosine(qvec, embv), text, url))
    scored.sort(key=lambda x: x[0], reverse=True)
    return scored[:k]


def answer(session_id: str, query: str) -> tuple[str, list[str]]:
    hits = retrieve(session_id, query, k=12)
    contexts = [t for _, t, _ in hits]
    urls = list({u for _, _, u in hits})
    # minimal synthesis without extra LLM cost
    text = "\n\n".join(f"- {c[:300]}..." for c in contexts)
    return text, urls
