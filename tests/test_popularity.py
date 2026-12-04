"""Tests for the Popularity Explorer (GET /popularity), using the music_db sample.

In the sample, the pop songs' danceability is 1.0, 0.85, 0.65, 0.62, and 0.45
(popularity 80, 70, 60, 50, and 40).
"""
import time

import src.routers.popularity as popularity_module
from src.cache import cache

RANGES = ["0.0-0.1", "0.1-0.2", "0.2-0.3", "0.3-0.4", "0.4-0.5",
          "0.5-0.6", "0.6-0.7", "0.7-0.8", "0.8-0.9", "0.9-1.0"]


def count_sql_calls(monkeypatch):
    """Swap in a run_query that records every call, so a test can tell cache hits from SQLite trips."""
    calls = []
    real_run_query = popularity_module.run_query

    def counting_run_query(*args):
        calls.append(args)
        return real_run_query(*args)

    monkeypatch.setattr(popularity_module, "run_query", counting_run_query)
    return calls


def get_buckets(client, **params):
    response = client.get("/popularity", params=params)
    assert response.status_code == 200
    return {bucket["range"]: bucket for bucket in response.json()["buckets"]}


def test_always_returns_all_10_ranges_in_order(client, music_db):
    response = client.get("/popularity", params={"feature": "danceability"})
    assert response.status_code == 200
    assert [bucket["range"] for bucket in response.json()["buckets"]] == RANGES


def test_all_genres_counts_each_song_once(client, music_db):
    buckets = get_buckets(client, feature="danceability")
    assert sum(bucket["tracks"] for bucket in buckets.values()) == 19   # not 20: one song is in 2 genres


def test_all_genres_averages(client, music_db):
    buckets = get_buckets(client, feature="danceability")
    assert buckets["0.3-0.4"] == {"range": "0.3-0.4", "avg_popularity": 43.3, "tracks": 3}
    assert buckets["0.7-0.8"] == {"range": "0.7-0.8", "avg_popularity": None, "tracks": 0}   # empty range


def test_one_genre(client, music_db):
    response = client.get("/popularity", params={"feature": "danceability", "genre": "pop"})
    body = response.json()
    assert body["feature"] == "danceability" and body["genre"] == "pop"
    buckets = {bucket["range"]: bucket for bucket in body["buckets"]}
    assert sum(bucket["tracks"] for bucket in buckets.values()) == 5
    assert buckets["0.6-0.7"] == {"range": "0.6-0.7", "avg_popularity": 55.0, "tracks": 2}
    assert buckets["0.0-0.1"] == {"range": "0.0-0.1", "avg_popularity": None, "tracks": 0}


def test_score_of_exactly_1_lands_in_the_last_range(client, music_db):
    buckets = get_buckets(client, feature="danceability", genre="pop")
    assert buckets["0.9-1.0"] == {"range": "0.9-1.0", "avg_popularity": 80.0, "tracks": 1}


def test_genre_ignores_spaces_and_capitals(client, music_db):
    assert get_buckets(client, feature="danceability", genre="  Pop ") == get_buckets(client, feature="danceability", genre="pop")


def test_blank_genre_means_all_genres(client, music_db):
    response = client.get("/popularity", params={"feature": "danceability", "genre": ""})
    assert response.status_code == 200
    assert response.json()["genre"] is None
    assert sum(bucket["tracks"] for bucket in response.json()["buckets"]) == 19


def test_features_not_on_the_list_get_422(client, music_db):
    assert client.get("/popularity", params={"feature": "tempo"}).status_code == 422
    assert client.get("/popularity", params={"feature": "danceability; DROP TABLE tracks"}).status_code == 422
    assert client.get("/popularity").status_code == 422   # feature is required


def test_unknown_genre_gets_404(client, music_db):
    response = client.get("/popularity", params={"feature": "energy", "genre": "polka"})
    assert response.status_code == 404
    assert "polka" in response.json()["detail"]


def test_same_request_twice_uses_the_cache(client, music_db, monkeypatch):
    calls = count_sql_calls(monkeypatch)
    first = client.get("/popularity", params={"feature": "valence", "genre": "jazz"})
    second = client.get("/popularity", params={"feature": "valence", "genre": "jazz"})
    assert first.json() == second.json()
    assert len(calls) == 1   # the second request never touched SQLite


def test_cached_answer_expires_after_the_ttl(client, music_db, monkeypatch):
    calls = count_sql_calls(monkeypatch)
    monkeypatch.setattr(cache, "ttl", 1)   # expire after 1 second instead of 5 minutes
    client.get("/popularity", params={"feature": "energy"})
    client.get("/popularity", params={"feature": "energy"})
    assert len(calls) == 1   # second request came from the cache
    time.sleep(1.2)
    client.get("/popularity", params={"feature": "energy"})
    assert len(calls) == 2   # the entry expired, so SQLite was asked again


def test_without_a_database_returns_503(client, missing_db):
    assert client.get("/popularity", params={"feature": "energy"}).status_code == 503
