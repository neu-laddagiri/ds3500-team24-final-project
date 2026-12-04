"""Shared test setup. pytest runs this automatically before the tests."""
import sqlite3
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from scripts.load_data import load
from src import database
from src.cache import cache
from src.main import app

SAMPLE_CSV = Path(__file__).resolve().parent.parent / "fixtures" / "sample_tracks.csv"


@pytest.fixture
def client():
    """Sends fake requests to our API without starting uvicorn."""
    return TestClient(app)


@pytest.fixture
def temp_db(tmp_path, monkeypatch):
    """A tiny throwaway database with one 3-row table. The app uses it instead of data/app.db."""
    db_file = tmp_path / "test.db"
    connection = sqlite3.connect(db_file)
    connection.execute("CREATE TABLE sample (id INTEGER, name TEXT)")
    connection.executemany("INSERT INTO sample VALUES (?, ?)", [(1, "a"), (2, "b"), (3, "c")])
    connection.commit()
    connection.close()
    monkeypatch.setattr(database, "get_db_path", lambda: db_file)
    return db_file


@pytest.fixture
def missing_db(tmp_path, monkeypatch):
    """Points the app at a database file that doesn't exist."""
    monkeypatch.setattr(database, "get_db_path", lambda: tmp_path / "missing.db")


@pytest.fixture
def sample_csv():
    """Path to fixtures/sample_tracks.csv, a 22-row sample in the same format as the real data."""
    return SAMPLE_CSV


@pytest.fixture
def music_db(tmp_path, monkeypatch):
    """The sample loaded into a throwaway database exactly like the real data, with the app
    pointed at it. Use this in your feature tests.

    What's in the sample: 5 songs each from acoustic, jazz, metal, and pop. "Crossover Song"
    (t05) is in both pop and jazz, one metal row is an exact duplicate, and one row has no
    track name. After loading: 19 tracks and 20 song-genre rows across 4 genres.
    """
    db_file = tmp_path / "music.db"
    load(SAMPLE_CSV, db_file)
    monkeypatch.setattr(database, "get_db_path", lambda: db_file)
    return db_file


@pytest.fixture(autouse=True)
def empty_cache():
    """Every test starts and ends with an empty cache."""
    cache.invalidate()
    yield
    cache.invalidate()
