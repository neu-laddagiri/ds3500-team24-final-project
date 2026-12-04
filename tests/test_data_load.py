"""Tests for the load script, GET /genres, and parse_genres, using fixtures/sample_tracks.csv."""
import sqlite3

import pandas as pd
import pytest
from fastapi import HTTPException

from scripts.load_data import TRACK_COLUMNS, load
from src.routers.genres import parse_genres


def query(db_file, sql):
    connection = sqlite3.connect(db_file)
    try:
        return connection.execute(sql).fetchall()
    finally:
        connection.close()


def test_sample_loads_to_the_expected_counts(sample_csv, tmp_path):
    counts = load(sample_csv, tmp_path / "test.db")
    assert counts == {"tracks": 19, "track_genres": 20, "genres": 4}


def test_row_with_no_track_name_is_dropped(music_db):
    assert query(music_db, "SELECT COUNT(*) FROM tracks WHERE track_id = 't20'") == [(0,)]


def test_exact_duplicate_row_is_dropped(music_db):
    rows = query(music_db, "SELECT COUNT(*) FROM track_genres WHERE track_id = 't12' AND genre = 'metal'")
    assert rows == [(1,)]


def test_song_in_two_genres_is_one_track_with_two_genre_rows(music_db):
    assert query(music_db, "SELECT COUNT(*) FROM tracks WHERE track_id = 't05'") == [(1,)]
    genres = query(music_db, "SELECT genre FROM track_genres WHERE track_id = 't05' ORDER BY genre")
    assert genres == [("jazz",), ("pop",)]


def test_tracks_table_has_only_our_columns(music_db):
    columns = [row[1] for row in query(music_db, "PRAGMA table_info(tracks)")]
    assert columns == TRACK_COLUMNS   # the CSV's leftover index column is gone


def test_explicit_is_saved_as_1_or_0(music_db):
    rows = query(music_db, "SELECT track_id FROM tracks WHERE explicit = 1 ORDER BY track_id")
    assert rows == [("t02",), ("t10",), ("t11",)]
    assert query(music_db, "SELECT DISTINCT explicit FROM tracks ORDER BY explicit") == [(0,), (1,)]


def test_missing_column_gives_a_clear_error(sample_csv, tmp_path):
    broken_csv = tmp_path / "broken.csv"
    pd.read_csv(sample_csv).drop(columns=["valence"]).to_csv(broken_csv, index=False)
    with pytest.raises(ValueError, match="valence"):
        load(broken_csv, tmp_path / "test.db")


def test_row_with_a_non_number_in_a_number_column_is_dropped(sample_csv, tmp_path):
    bad_csv = tmp_path / "bad.csv"
    df = pd.read_csv(sample_csv)
    df["popularity"] = df["popularity"].astype(object)
    df.loc[df["track_id"] == "t19", "popularity"] = "abc"   # t19 is an acoustic song
    df.to_csv(bad_csv, index=False)
    counts = load(bad_csv, tmp_path / "test.db")
    assert counts == {"tracks": 18, "track_genres": 19, "genres": 4}


def test_genres_endpoint_lists_every_genre_alphabetically(client, music_db):
    response = client.get("/genres")
    assert response.status_code == 200
    assert response.json() == {"genres": ["acoustic", "jazz", "metal", "pop"]}


def test_genres_endpoint_uses_the_cache(client, music_db, monkeypatch):
    import src.routers.genres as genres_module
    calls = []
    real_run_query = genres_module.run_query

    def counting_run_query(*args):
        calls.append(args)
        return real_run_query(*args)

    monkeypatch.setattr(genres_module, "run_query", counting_run_query)
    client.get("/genres")
    client.get("/genres")
    assert len(calls) == 1   # the second request was answered from the cache


def test_parse_genres_trims_lowercases_dedupes_and_sorts(music_db):
    assert parse_genres(" Pop, metal ,pop,", 1, 4) == ["metal", "pop"]


def test_parse_genres_wrong_count_is_422(music_db):
    with pytest.raises(HTTPException) as too_few:
        parse_genres("pop", 2, 4)
    assert too_few.value.status_code == 422
    with pytest.raises(HTTPException) as none_picked:
        parse_genres("", 1, 4)
    assert none_picked.value.status_code == 422


def test_parse_genres_unknown_genre_is_404(music_db):
    with pytest.raises(HTTPException) as unknown:
        parse_genres("pop,polka", 1, 4)
    assert unknown.value.status_code == 404
    assert "polka" in unknown.value.detail
