"""Shared test setup. pytest runs this automatically before the tests."""
import sqlite3

import pytest
from fastapi.testclient import TestClient

from src import database
from src.cache import cache
from src.main import app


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


@pytest.fixture(autouse=True)
def empty_cache():
    """Every test starts and ends with an empty cache."""
    cache.invalidate()
    yield
    cache.invalidate()
