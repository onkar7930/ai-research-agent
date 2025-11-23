from collections import Counter, defaultdict
import re
from backend.store.db import get_db
from backend.nlp.sentiment import polarity_score

TOKEN = re.compile(r"[A-Za-z][A-Za-z\-']+")
STOP = set("""a an the and or but if while when of for on to with without from into over under between by in out up down is are was were be been being this that these those i you he she it we they them us our your their not can't won't don't""".split())


def _ngrams(tokens, n=2):
    return [" ".join(tokens[i:i+n]) for i in range(len(tokens)-n+1)]


def build_painpoint_insights(session_id: str, topk=8):
    # pull chunks joined with document urls
    q = """
    select v.text, d.url
    from vectors v
    join documents d on d.id = v.doc_id
    where d.session_id = %s
    """
    rows = []
    with get_db() as conn, conn.cursor() as cur:
        cur.execute(q, (session_id,))
        rows = cur.fetchall()

    # tokenize + ngram frequency
    freq = Counter()
    bucket = defaultdict(list)
    for text, url in rows:
        toks = [t.lower() for t in TOKEN.findall(text) if t.lower() not in STOP]
        for g in _ngrams(toks, 2) + _ngrams(toks, 3):
            if len(g) < 5: continue
            freq[g] += 1
            bucket[g].append((text[:240], url))

    # pick top labels and compute naive sentiment
    labels = [lbl for lbl, _ in freq.most_common(200)]
    insights = []
    for lbl in labels[:topk]:
        examples = bucket[lbl][:5]
        sents = [polarity_score(t) for (t, _) in examples]
        avg_s = sum(sents)/max(1,len(sents))
        evidence_urls = list({u for (_,u) in examples})
        insights.append({
            "label": lbl,
            "count": len(bucket[lbl]),
            "avg_sentiment": round(avg_s, 3),
            "examples": [{"quote":t, "url":u} for (t,u) in examples]
        })

    # store
    if insights:
        dq = "delete from insights where session_id=%s and type='painpoint'"
        iq = "insert into insights(session_id, type, payload, evidence_urls) values (%s,'painpoint',%s,%s)"
        with get_db() as conn, conn.cursor() as cur:
            cur.execute(dq, (session_id,))
            for ins in insights:
                urls = [e["url"] for e in ins["examples"]]
                cur.execute(iq, (session_id, psycopg2.extras.Json(ins), urls))
            conn.commit()
