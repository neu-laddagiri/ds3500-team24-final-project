"""Popularity Explorer page: does more of a trait go with more popular songs?"""
import pandas as pd
import streamlit as st

from api_client import get_json

# What the user sees in the dropdown -> the name the API expects.
FEATURES = {
    "Danceability": "danceability",
    "Energy": "energy",
    "Happiness (valence)": "valence",
    "Acousticness": "acousticness",
    "Instrumentalness": "instrumentalness",
    "Speechiness (how wordy)": "speechiness",
    "Liveness (sounds live)": "liveness",
}
ALL_GENRES = "All genres"
MIN_SONGS = 20   # ranges with fewer songs than this are too noisy to call "most popular"

st.title("Popularity Explorer")
st.caption("Does more of a trait go with more popular songs? Pick a trait, and songs are sorted "
           "into 10 groups from least to most of it. The line shows each group's average "
           "popularity on Spotify's 0-100 scale.")

genre_list = get_json("/genres")
if genre_list:
    trait_column, genre_column = st.columns(2)
    trait = trait_column.selectbox("Audio trait", list(FEATURES))
    genre = genre_column.selectbox("Genre", [ALL_GENRES] + genre_list["genres"])

    params = {"feature": FEATURES[trait]}
    if genre != ALL_GENRES:
        params["genre"] = genre
    data = get_json("/popularity", params=params)

    if data:
        df = pd.DataFrame(data["buckets"])
        where = "all genres" if data["genre"] is None else data["genre"]
        st.subheader(f"Average popularity by {trait.lower()} ({where}, {int(df['tracks'].sum()):,} songs)")

        # Readable column names, so the chart axes say what they show instead of "avg_popularity".
        range_label = f"{trait.split(' (')[0]} range"      # "Happiness (valence)" -> "Happiness range"
        chart = df.rename(columns={"range": range_label, "avg_popularity": "Average popularity", "tracks": "Songs"})
        st.line_chart(chart, x=range_label, y="Average popularity")

        solid = df[df["tracks"] >= MIN_SONGS]
        if not solid.empty:
            best = solid.loc[solid["avg_popularity"].idxmax()]
            st.info(f"Most popular group with at least {MIN_SONGS} songs: {best['range']} "
                    f"(average popularity {best['avg_popularity']:.1f}, {int(best['tracks']):,} songs)")

        st.caption("How many songs are in each group. Groups with only a few songs are noisy, "
                   "so don't read much into their averages.")
        st.bar_chart(chart, x=range_label, y="Songs")
