"""Mood Map page: where a genre's songs land on energy vs. happiness."""
import altair as alt
import pandas as pd
import streamlit as st

from api_client import get_json

ENERGY = "Energy"
HAPPINESS = "Happiness (valence)"
LINE_COLOR = "#9e9e9e"   # readable on both the dark and the light theme

st.title("Mood Map")
st.caption("Pick up to 4 genres and see where their songs land on energy vs. happiness (Spotify's valence "
           "score). The dashed lines at 0.5 split the chart into four moods. Hover over a dot to see the song.")

genre_list = get_json("/genres")
if genre_list:
    selected = st.multiselect("Choose 1-4 genres", options=genre_list["genres"], max_selections=4)

    if not selected:
        st.info("Pick at least one genre to see its mood map.")
    else:
        data = get_json("/mood-map", params={"genres": ",".join(selected)})
        if data:
            points = pd.DataFrame(data["points"])
            dots = alt.Chart(points).mark_circle(size=40, opacity=0.5).encode(
                x=alt.X("energy:Q", title=ENERGY, scale=alt.Scale(domain=[0, 1])),
                y=alt.Y("valence:Q", title=HAPPINESS, scale=alt.Scale(domain=[0, 1])),
                color=alt.Color("genre:N", title="Genre"),
                tooltip=[
                    alt.Tooltip("track_name:N", title="Song"),
                    alt.Tooltip("artists:N", title="Artists"),
                    alt.Tooltip("genre:N", title="Genre"),
                    alt.Tooltip("energy:Q", title="Energy"),
                    alt.Tooltip("valence:Q", title="Happiness"),
                ],
            )
            # The 0.5 split lines, and a name in each corner. Every layer uses the same axis
            # titles so the axes don't pick up extra names.
            split_x = alt.Chart(pd.DataFrame({"x": [0.5]})).mark_rule(strokeDash=[6, 4], color=LINE_COLOR).encode(
                x=alt.X("x:Q", title=ENERGY))
            split_y = alt.Chart(pd.DataFrame({"y": [0.5]})).mark_rule(strokeDash=[6, 4], color=LINE_COLOR).encode(
                y=alt.Y("y:Q", title=HAPPINESS))
            right_names = pd.DataFrame({"x": [0.98, 0.98], "y": [0.97, 0.03], "name": ["Upbeat", "Intense"]})
            left_names = pd.DataFrame({"x": [0.02, 0.02], "y": [0.97, 0.03], "name": ["Chill", "Sad"]})
            names = [
                alt.Chart(df).mark_text(align=side, fontSize=14, fontWeight="bold", color=LINE_COLOR).encode(
                    x=alt.X("x:Q", title=ENERGY), y=alt.Y("y:Q", title=HAPPINESS), text="name:N")
                for df, side in [(right_names, "right"), (left_names, "left")]
            ]
            chart = (dots + split_x + split_y + names[0] + names[1]).properties(width=700, height=480)
            st.altair_chart(chart)

            st.subheader("Share of each genre's songs in each mood")
            corners = pd.DataFrame(data["corners"]).rename(columns={
                "genre": "Genre", "tracks": "Songs", "upbeat": "Upbeat %",
                "intense": "Intense %", "sad": "Sad %", "chill": "Chill %",
            })
            st.dataframe(corners, hide_index=True)
