"""Vibe Check home page.

Start it from the project folder (with the API already running in another terminal):
    streamlit run frontend/Home.py
"""
import streamlit as st

from api_client import get_json

st.set_page_config(page_title="Vibe Check", page_icon="🎧", layout="wide")

st.title("Vibe Check")
st.subheader("What does a genre actually sound like?")
st.write("Explore Spotify genres by mood, by sound, and by what goes with popular songs. "
         "Pick a page from the sidebar:")
st.markdown(
    "- **Mood Map:** see where a genre's songs land on energy vs. happiness\n"
    "- **Genre Profile:** compare the average sound of 2 to 4 genres side by side\n"
    "- **Popularity Explorer:** check whether more of a trait goes with more popular songs"
)

health = get_json("/health")
if health:
    if not health["database_loaded"]:
        st.warning("The database isn't loaded yet. From the project folder, run "
                   "`python -m scripts.load_data`, then refresh this page.")
    else:
        tables = get_json("/tables")
        genres = get_json("/genres")
        if tables and genres:
            rows = {table["table"]: table["rows"] for table in tables["tables"]}
            songs_column, genres_column = st.columns(2)
            songs_column.metric("Songs", f"{rows.get('tracks', 0):,}")
            genres_column.metric("Genres", len(genres["genres"]))
