"""Home page of the Streamlit app.

Start it from the project folder (with the API already running in another terminal):
    streamlit run frontend/Home.py
Feature pages go in frontend/pages/ (copy page_template.py to start one).
"""
import pandas as pd
import streamlit as st

from api_client import get_json

st.set_page_config(page_title="Team 24 Project", layout="wide")

st.title("Team 24 Project")  # TODO: our app's real name once we pick the topic
st.write("Pick a feature from the sidebar.")  # TODO: one sentence on who the app is for

health = get_json("/health")
if health:
    if health["database_loaded"]:
        st.success("The API is running and the database is loaded.")
        info = get_json("/tables")
        if info and info["tables"]:
            st.subheader("Data in SQLite")
            st.dataframe(pd.DataFrame(info["tables"]), hide_index=True)
    else:
        st.warning("The API is running, but the database isn't loaded yet. Run the load script, then refresh this page.")
