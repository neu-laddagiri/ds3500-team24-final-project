"""One place for every Streamlit page to call our FastAPI backend."""
from pathlib import Path

import requests
import streamlit as st
import yaml

CONFIG_PATH = Path(__file__).resolve().parent.parent / "config" / "config.yaml"
with open(CONFIG_PATH, encoding="utf-8") as config_file:
    API_URL = yaml.safe_load(config_file)["api"]["base_url"]


def get_json(path, params=None):
    """GET API_URL + path and return the JSON. If anything goes wrong, show a red
    error box on the page and return None, so the page can just check `if data:`."""
    url = f"{API_URL}{path}"
    try:
        response = requests.get(url, params=params, timeout=10)
    except requests.exceptions.ConnectionError:
        st.error(f"Can't reach the API at {API_URL}. Start it with: uvicorn src.main:app --reload")
        return None
    except requests.exceptions.Timeout:
        st.error("The API took longer than 10 seconds to answer. Try again.")
        return None
    if response.status_code != 200:
        try:
            body = response.json()
            detail = body.get("detail", body) if isinstance(body, dict) else body
        except ValueError:
            detail = response.text
        st.error(f"API error {response.status_code}: {detail}")
        return None
    return response.json()
