"""Tests for GET /mood-map, using the music_db sample data."""
import pytest

from src.cache import cache
from src.routers.mood_map import corner_of

# Expected corner percentages for the sample data (from the plan in mood_map.py).
EXPECTED = {
    "pop":      {"tracks": 5, "upbeat": 60.0, "intense": 20.0, "sad": 0.0,  "chill": 20.0},
    "jazz":     {"tracks": 5, "upbeat": 20.0, "intense": 0.0,  "sad": 40.0, "chill": 40.0},
    "metal":    {"tracks": 5, "upbeat": 20.0, "intense": 60.0, "sad": 20.0, "chill": 0.0},
    "acoustic": {"tracks": 5, "upbeat": 0.0,  "intense": 0.0,  "sad": 40.0, "chill": 60.0},
}


@pytest.fixture(autouse=True)
def clear_mood_map_cache():
    """Start every test with an empty mood-map cache."""
    cache.invalidate("mood-map")


@pytest.mark.parametrize("genre", EXPECTED)
def test_corner_percentages_for_each_genre(client, music_db, genre):
    response = client.get("/mood-map", params={"genres": genre})
    assert response.status_code == 200
    assert response.json()["corners"] == [{"genre": genre, **EXPECTED[genre]}]


def test_corner_percentages_add_up_to_100(client, music_db):
    corners = client.get("/mood-map", params={"genres": "pop,jazz,metal,acoustic"}).json()["corners"]
    for entry in corners:
        total = entry["upbeat"] + entry["intense"] + entry["sad"] + entry["chill"]
        assert total == pytest.approx(100.0)


def test_two_genres_come_back_sorted_with_all_points(client, music_db):
    data = client.get("/mood-map", params={"genres": "pop,metal"}).json()
    assert data["genres"] == ["metal", "pop"]
    assert [c["genre"] for c in data["corners"]] == ["metal", "pop"]
    assert len(data["points"]) == 10   # 5 pop songs + 5 metal songs


def test_each_point_has_the_expected_fields(client, music_db):
    point = client.get("/mood-map", params={"genres": "pop"}).json()["points"][0]
    assert set(point) == {"track_name", "artists", "genre", "energy", "valence"}
    assert point["genre"] == "pop"


def test_genre_order_and_spacing_do_not_change_the_result(client, music_db):
    first = client.get("/mood-map", params={"genres": "pop,metal"}).json()
    second = client.get("/mood-map", params={"genres": " Metal , pop"}).json()
    assert first == second


def test_corner_of_splits_at_half_and_half_counts_as_high():
    assert corner_of(0.8, 0.8) == "upbeat"
    assert corner_of(0.8, 0.2) == "intense"
    assert corner_of(0.2, 0.2) == "sad"
    assert corner_of(0.2, 0.8) == "chill"
    assert corner_of(0.5, 0.5) == "upbeat"   # exactly 0.5 is high
    assert corner_of(0.5, 0.49) == "intense"
    assert corner_of(0.49, 0.5) == "chill"


def test_mood_map_uses_the_cache(client, music_db, monkeypatch):
    import src.routers.mood_map as mood_map_module
    calls = []
    real_run_query = mood_map_module.run_query

    def counting_run_query(*args):
        calls.append(args)
        return real_run_query(*args)

    monkeypatch.setattr(mood_map_module, "run_query", counting_run_query)
    client.get("/mood-map", params={"genres": "pop"})
    client.get("/mood-map", params={"genres": "pop"})
    assert len(calls) == 1   # the second request was answered from the cache


def test_unknown_genre_is_404(client, music_db):
    response = client.get("/mood-map", params={"genres": "pop,polka"})
    assert response.status_code == 404
    assert "polka" in response.json()["detail"]


def test_missing_or_empty_genres_is_422(client, music_db):
    assert client.get("/mood-map").status_code == 422
    assert client.get("/mood-map", params={"genres": ""}).status_code == 422


def test_more_than_four_genres_is_422(client, music_db):
    response = client.get("/mood-map", params={"genres": "pop,jazz,metal,acoustic,blues"})
    assert response.status_code == 422