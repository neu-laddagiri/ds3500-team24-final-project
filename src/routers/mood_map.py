"""Mood Map (Linfeng): where a genre's songs land on energy vs. happiness (valence).

The plan we agreed on:
    GET /mood-map?genres=pop,metal          (1 to 4 genres)

    1. genres = parse_genres(genres, 1, 4)    from src.routers.genres (handles the 422/404s)
    2. Check the cache:  cache.get("mood-map", {"genres": ",".join(genres)})
    3. SQL: every song in those genres with its energy and valence:
           SELECT t.track_name, t.artists, g.genre, t.energy, t.valence
           FROM tracks t JOIN track_genres g ON t.track_id = g.track_id
           WHERE g.genre IN (?, ?)            (one ? per genre)
    4. Corners, split at 0.5 (0.5 itself counts as high):
           upbeat  = energy >= 0.5 and valence >= 0.5
           intense = energy >= 0.5 and valence <  0.5
           sad     = energy <  0.5 and valence <  0.5
           chill   = energy <  0.5 and valence >= 0.5
       For each genre: the percent of its songs in each corner, rounded to 1 decimal.
    5. Return (and cache):
           {"genres": ["metal", "pop"],
            "points":  [{"track_name": ..., "artists": ..., "genre": ..., "energy": ..., "valence": ...}],
            "corners": [{"genre": "pop", "tracks": 5, "upbeat": 60.0, "intense": 20.0,
                         "sad": 0.0, "chill": 20.0}]}

With the test sample (the music_db fixture), the corners come out to:
    pop       upbeat 60, intense 20, sad 0,  chill 20
    jazz      upbeat 20, intense 0,  sad 40, chill 40   (one jazz song has energy exactly 0.5)
    metal     upbeat 20, intense 60, sad 20, chill 0
    acoustic  upbeat 0,  intense 0,  sad 40, chill 60

Copy the pattern from feature_template.py. This file is already plugged into src/main.py.
"""
from fastapi import APIRouter

router = APIRouter(tags=["mood-map"])
