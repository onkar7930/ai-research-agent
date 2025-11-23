import streamlit as st
import os, datetime, psycopg2.extras
from backend.store.db import get_db
from backend.ingest.appstore import fetch_appstore_reviews
from backend.ingest.web import fetch_rss_or_page
from scripts.precompute_session import embed_session

st.set_page_config(page_title="AI Research Agent — Setup")
st.title("AI Product Research Agent — New Session")

with st.form("setup"):
    goal = st.text_input("Goal", value="Identify top pain points in onboarding for note-taking apps")
    competitors = st.text_input("Competitors (comma separated)", value="Notion, Evernote, Mem, Supernotes")
    app_ids = st.text_input("App Store App IDs (comma separated)", help="e.g., 123456789,987654321 (one per competitor)")
    web_urls = st.text_area("Changelog / Blog URLs (one per line)")
    days = st.number_input("Time window (days)", min_value=7, max_value=365, value=90)
    submitted = st.form_submit_button("Run Session")

if submitted:
    start = datetime.date.today() - datetime.timedelta(days=int(days))
    end = datetime.date.today()
    comp_list = [c.strip() for c in competitors.split(",") if c.strip()]
    srcs = ["appstore"] + (["web"] if web_urls.strip() else [])

    # create session
    with get_db() as conn, conn.cursor() as cur:
        cur.execute("insert into sessions(title, goal, competitors, sources, start_date, end_date) values (%s,%s,%s,%s,%s,%s) returning id",
                    (f"{goal[:40]}...", goal, comp_list, srcs, start, end))
        session_id = cur.fetchone()[0]
        conn.commit()

    st.info("Session created. Starting ingestion…")

    # App Store reviews
    ids = [a.strip() for a in app_ids.split(",") if a.strip()]
    for aid in ids:
        with st.spinner(f"Fetching App Store reviews for {aid}…"):
            try:
                fetch_appstore_reviews(session_id, aid)
                st.success(f"App Store reviews added for {aid}")
            except Exception as e:
                st.warning(f"Failed for {aid}: {e}")

    # Web URLs
    url_list = [u.strip() for u in web_urls.splitlines() if u.strip()]
    if url_list:
        with st.spinner("Fetching changelogs/blogs…"):
            fetch_rss_or_page(session_id, url_list)
            st.success("Web sources added")

    # Precompute vectors & insights
    with st.spinner("Chunking + embedding + insights…"):
        embed_session(session_id)
        st.success("Index built & insights computed")

    st.success("Done! Open Explore page to start asking questions.")
    st.session_state["last_session"] = str(session_id)
    st.page_link("Explore.py", label="→ Go to Explore")
