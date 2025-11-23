import os, hashlib, requests
from typing import List, Dict, Tuple
import psycopg2.extras
from backend.store.db import get_db, fetch_cached_vectors, save_cached_vectors

EMBED_MODEL = os.getenv("EMBEDDING_MODEL", "text-embedding-3-small")
EMBED_KEY = os.getenv("EMBEDDING_API_KEY")


def _hash_text(t: str) -> str:
    return hashlib.sha256(t.encode("utf-8")).hexdigest()


def embed_texts(texts: List[str]) -> List[List[float]]:
    hashes = [_hash_text(t) for t in texts]
    cached = fetch_cached_vectors(hashes)
    need = [(i, t) for i, (t, h) in enumerate(zip(texts, hashes)) if h not in cached]

    fresh: Dict[str, List[float]] = {}
    if need:
        payload = {"model": EMBED_MODEL, "input": [t for _, t in need]}
        r = requests.post(
            "https://api.openai.com/v1/embeddings",
            headers={"Authorization": f"Bearer {EMBED_KEY}", "Content-Type": "application/json"},
            json=payload, timeout=60
        )
        r.raise_for_status()
        vecs = [d["embedding"] for d in r.json()["data"]]
        for (i, t), v in zip(need, vecs):
            fresh[_hash_text(t)] = v
        save_cached_vectors(list(fresh.items()))

    out = []
    for t, h in zip(texts, hashes):
        out.append(cached.get(h, fresh[h]))
    return out
