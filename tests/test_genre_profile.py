"""Tests for the Genre Profile (GET /genre-profile), using the music_db sample.
"""
import src.routers.genre_profile as genre_profile_module


def get_profiles(client, genres):
    response = client.get("/genre-profile", params={"genres": genres})
    assert response.status_code == 200
    return response.json()["profiles"]


def test_returns_sorted_profiles_with_average_features(client, music_db):
    profiles = get_profiles(client, ["metal", "jazz"])

    assert [profile["genre"] for profile in profiles] == ["jazz", "metal"]
    jazz, metal = profiles
    assert jazz == {
        "genre": "jazz",
        "tracks": 5,
        "danceability": 0.35,
        "energy": 0.35,
        "valence": 0.53,
        "acousticness": 0.7,
        "instrumentalness": 0.53,
        "speechiness": 0.038,
        "liveness": 0.152,
        "avg_tempo": 96.0,
    }
    assert metal["tracks"] == 5
    assert metal["energy"] == 0.814
    assert metal["avg_tempo"] == 151.0


def test_accepts_four_genres(client, music_db):
    profiles = get_profiles(client, ["acoustic", "jazz", "metal", "pop"])
    assert [profile["genre"] for profile in profiles] == [
        "acoustic", "jazz", "metal", "pop"
    ]


def test_requires_two_to_four_genres(client, music_db):
    assert client.get("/genre-profile").status_code == 422
    assert client.get(
        "/genre-profile",
        params={"genres": ["jazz"]},
    ).status_code == 422
    assert client.get(
        "/genre-profile",
        params={"genres": ["acoustic", "jazz", "metal", "pop", "polka"]},
    ).status_code == 422


def test_unknown_genre_returns_404(client, music_db):
    response = client.get(
        "/genre-profile",
        params={"genres": ["jazz", "polka"]},
    )
    assert response.status_code == 404
    assert "polka" in response.json()["detail"]


def test_normalized_requests_share_cached_result(client, music_db, monkeypatch):
    calls = []
    real_run_query = genre_profile_module.run_query

    def counting_run_query(*args):
        calls.append(args)
        return real_run_query(*args)

    monkeypatch.setattr(genre_profile_module, "run_query", counting_run_query)
    first = client.get(
        "/genre-profile",
        params={"genres": ["jazz", "metal"]},
    )
    second = client.get(
        "/genre-profile",
        params={"genres": [" Metal ", "JAZZ"]},
    )

    assert first.status_code == second.status_code == 200
    assert first.json() == second.json()
    assert len(calls) == 1


def test_without_a_database_returns_503(client, missing_db):
    response = client.get(
        "/genre-profile",
        params={"genres": ["jazz", "metal"]},
    )
    assert response.status_code == 503
