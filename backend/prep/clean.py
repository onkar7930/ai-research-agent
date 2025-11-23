import re

def normalize_text(t: str) -> str:
    t = re.sub(r"\s+", " ", t)
    return t.strip()


def chunk_text(t: str, max_chars=800, overlap=100):
    t = t.strip()
    chunks = []
    i = 0
    while i < len(t):
        j = min(len(t), i + max_chars)
        chunks.append(t[i:j])
        i = j - overlap
        if i < 0: i = 0
    return chunks
