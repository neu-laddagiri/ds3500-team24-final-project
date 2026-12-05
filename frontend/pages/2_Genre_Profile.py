"""Genre Profile page: Want to compare the audio features of different genres?"""
import pandas as pd
import streamlit as st

from api_client import get_json

st.title("Genre Profile")
st.caption("Want to compare the audio features of different genres? Choose 2-4 genres to compare the average sound of. " \
           "Compare with side-by-side bar chart of their average audio features ")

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
                    "valence": "Valence",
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
                    profiles.reset_index(),
                    x="genre",
                    y="avg_tempo",
                    color="genre",
                    y_label="Average tempo (BPM)",
                )
                st.subheader("Track counts")
                st.dataframe(
                    profiles[["tracks"]].reset_index(),
                    hide_index=True,
                )
