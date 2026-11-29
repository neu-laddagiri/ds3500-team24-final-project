"""TEMPLATE for a feature page. To start your page:

1. Copy this file into frontend/pages/ and name it like 1_My_Feature.py
   (the number sets the order in the sidebar, the rest becomes the page name).
2. Swap in your endpoint, inputs, and chart.

Files sitting directly in frontend/ (like this one) don't show up as pages,
so this does nothing until you copy it.
"""
import pandas as pd
import streamlit as st

from api_client import get_json

st.title("My Feature")
st.caption("One sentence on what this page helps the user do.")

name = st.text_input("Name")
limit = st.slider("How many results", min_value=1, max_value=100, value=10)

if st.button("Show results"):
    if not name:
        st.warning("Type a name first.")
    else:
        data = get_json("/my-feature", params={"name": name, "limit": limit})
        if data:
            st.write(f"{data['count']} results")
            st.dataframe(pd.DataFrame(data["rows"]), hide_index=True)
