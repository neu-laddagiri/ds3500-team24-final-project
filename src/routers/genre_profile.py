"""Genre Profile (Avi): compare the average sound of 2 to 4 genres side by side.

    GET /genre-profile?genres=pop,metal,jazz     (2 to 4 genres)

2-4 genres are provided and for each genre the number of tracks, 
as well as the average score for each audio feature is displayed.
"""
from fastapi import APIRouter, HTTPException, Query

from src.cache import cache
from src.database import run_query
from src.routers.genres import parse_genres


router = APIRouter(tags=["genre-profile"])

@router.get("/genre-profile")
def genre_profile(
    genres: list[str] = Query(..., description="Choose 2-4 genres to compare the average sound of"),
):

    genres = parse_genres(",".join(genres), 2, 4)

    cached = cache.get("genre-profile", {"genres": ",".join(genres)})
    if cached is not None:
        return cached

    placeholders = ",".join(["?"] * len(genres))

    rows = run_query(
        f"SELECT g.genre, COUNT(*) AS tracks, "
        f"ROUND(AVG(t.danceability), 3) AS danceability, ROUND(AVG(t.energy), 3) AS energy, "
        f"ROUND(AVG(t.valence), 3) AS valence, ROUND(AVG(t.acousticness), 3) AS acousticness, "
        f"ROUND(AVG(t.instrumentalness), 3) AS instrumentalness, "
        f"ROUND(AVG(t.speechiness), 3) AS speechiness, "
        f"ROUND(AVG(t.liveness), 3) AS liveness, ROUND(AVG(t.tempo), 1) AS avg_tempo "
        f"FROM tracks t JOIN track_genres g ON t.track_id = g.track_id "
        f"WHERE g.genre IN ({placeholders}) "
        f"GROUP BY g.genre ORDER BY g.genre",
        tuple(genres),
    )
    if not rows:
        raise HTTPException(status_code=404, detail=f"No results for '{genres}'")

    result = {"profiles": rows}
    cache.set("genre-profile", {"genres": ",".join(genres)}, result)

    return result
