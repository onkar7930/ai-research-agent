import streamlit as st
import pandas as pd
from backend.store.db import get_db
from backend.nlp.rag import answer

st.set_page_config(page_title="AI Research Agent — Explore")
st.title("Explore Session")

# pick a session
with get_db() as conn, conn.cursor() as cur:
    cur.execute("select id, title, created_at from sessions order by created_at desc limit 20")
    sessions = cur.fetchall()

sid_to_title = {str(i): f"{t} ({c.strftime('%Y-%m-%d')})" for (i,t,c) in sessions}

sid = st.selectbox("Session", options=list(sid_to_title.keys()), format_func=lambda x: sid_to_title[x])

# show pain points
st.subheader("Top pain-point clusters")
with get_db() as conn, conn.cursor() as cur:
    cur.execute("select payload from insights where session_id=%s and type='painpoint'", (sid,))
    rows = [r[0] for r in cur.fetchall()]

if rows:
    df = pd.DataFrame([{**r, "evidence_count": len(r.get("examples", []))} for r in rows])
    st.dataframe(df[["label","count","avg_sentiment","evidence_count"]].sort_values("count", ascending=False), use_container_width=True)
else:
    st.info("No insights yet. Run a session from the Home page.")

st.divider()

# Q&A
st.subheader("Ask a question about this session")
q = st.text_input("Question", value="Compare onboarding complaints across competitors in the last 90 days")
if st.button("Answer"):
    with st.spinner("Retrieving & composing answer…"):
        text, urls = answer(sid, q)
    st.markdown("### Answer (context snippets)")
    st.write(text)
    if urls:
        st.markdown("### Sources")
        for u in urls[:10]:
            st.write(f"- {u}")

st.divider()

# Export CSV of insights
if st.button("Download insights CSV"):
    from io import StringIO
    csv = pd.DataFrame(rows).to_csv(index=False)
    st.download_button("Save insights.csv", data=csv, file_name="insights.csv", mime="text/csv")
