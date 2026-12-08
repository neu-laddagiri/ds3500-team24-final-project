"""Genre Profile page: Want to compare the audio features of different genres?"""
import pandas as pd
import streamlit as st

from api_client import get_json

st.title("Genre Profile")
st.caption("Pick 2 to 4 genres and compare their average sound side by side. Each audio feature "
           "is scored from 0 to 1 by Spotify. Happiness is Spotify's valence score, speechiness is how "
           "wordy a track is, and liveness is how likely it was recorded live.")

genre_data = get_json("/genres")

if genre_data:
    selected: list[str] = st.multiselect(
        "Choose 2-4 genres",
        options=genre_data["genres"],
        max_selections=4,
    )

    if st.button("Compare genres"):
        if len(selected) < 2:
            st.warning("Choose at least 2 genres.")
        else:
            data = get_json("/genre-profile", params={"genres": selected})
            if data:
                profiles = pd.DataFrame(data["profiles"]).set_index("genre")
                features = {
                    "danceability": "Danceability",
                    "energy": "Energy",
                    "valence": "Happiness",
                    "acousticness": "Acousticness",
                    "instrumentalness": "Instrumentalness",
                    "speechiness": "Speechiness",
                    "liveness": "Liveness",
                }
                chart_data = profiles[list(features)].rename(columns=features).T
                chart_data.index.name = "Audio feature"

                st.subheader("Average audio features by genre")
                st.bar_chart(chart_data, stack=False, y_label="Average score (0-1)")
                st.subheader("Average tempo by genre")
                st.bar_chart(
                    profiles.reset_index().rename(columns={"genre": "Genre"}),
                    x="Genre",
                    y="avg_tempo",
                    color="Genre",
                    y_label="Average tempo (BPM)",
                )
                st.subheader("Songs per genre")
                st.dataframe(
                    profiles[["tracks"]].reset_index().rename(columns={"genre": "Genre", "tracks": "Songs"}),
                    hide_index=True,
                )
