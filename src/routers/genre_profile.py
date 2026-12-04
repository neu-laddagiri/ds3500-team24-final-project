"""Genre Profile (Avi): compare the average sound of 2 to 4 genres side by side.

The plan we agreed on:
    GET /genre-profile?genres=pop,metal,jazz     (2 to 4 genres)

    1. genres = parse_genres(genres, 2, 4)    from src.routers.genres (handles the 422/404s)
    2. Check the cache:  cache.get("genre-profile", {"genres": ",".join(genres)})
    3. SQL (one GROUP BY does it):
           SELECT g.genre, COUNT(*) AS tracks,
                  AVG(t.danceability) AS danceability, AVG(t.energy) AS energy,
                  AVG(t.valence) AS valence, AVG(t.acousticness) AS acousticness,
                  AVG(t.instrumentalness) AS instrumentalness, AVG(t.speechiness) AS speechiness,
                  AVG(t.liveness) AS liveness, AVG(t.tempo) AS avg_tempo
           FROM tracks t JOIN track_genres g ON t.track_id = g.track_id
           WHERE g.genre IN (?, ?, ?)            (one ? per genre)
           GROUP BY g.genre ORDER BY g.genre
    4. Round the features to 3 decimals and avg_tempo to 1.
    5. Return (and cache):
           {"profiles": [{"genre": "jazz", "tracks": 5, "danceability": 0.35, "energy": 0.35,
                          "valence": 0.53, "acousticness": 0.7, "instrumentalness": 0.53,
                          "speechiness": 0.038, "liveness": 0.152, "avg_tempo": 96.0}, ...]}

With the test sample (the music_db fixture), those jazz numbers are the real answer, and
metal's average energy is 0.814 and its average tempo is 151.0.

Copy the pattern from feature_template.py. This file is already plugged into src/main.py.
"""
from fastapi import APIRouter

router = APIRouter(tags=["genre-profile"])
