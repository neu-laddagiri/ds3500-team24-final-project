"""Popularity Explorer (Lokesh): does more of an audio trait go with more popular songs?

    GET /popularity?feature=danceability&genre=pop      (genre is optional)

Songs are sorted into 10 equal ranges of the chosen feature (0.0-0.1, 0.1-0.2, ..., 0.9-1.0),
and each range gets the average popularity (0-100) of its songs plus how many songs are in it.
"""
from typing import Literal, Optional

from fastapi import APIRouter, HTTPException, Query

from src.cache import cache
from src.database import run_query
from src.routers.genres import all_genres

router = APIRouter(tags=["popularity"])

# The only features allowed. FastAPI rejects anything else with a 422 before our code runs.
AudioFeature = Literal["danceability", "energy", "valence", "acousticness",
                       "instrumentalness", "speechiness", "liveness"]
BUCKETS = 10


@router.get("/popularity")
def popularity(
    feature: AudioFeature = Query(..., description="Which 0-1 audio feature to sort songs by"),
    genre: Optional[str] = Query(None, description="Only look at one genre (leave it out for all genres)"),
):
    # An empty or blank genre means "all genres". Otherwise it has to be a real genre.
    genre = (genre or "").strip().lower() or None
    if genre is not None and genre not in all_genres():
        raise HTTPException(status_code=404, detail=f"Unknown genre: {genre}")

    params = {"feature": feature, "genre": genre}
    cached = cache.get("popularity", params)
    if cached is not None:
        return cached

    # Which of the 10 ranges each song falls in: 0.37 -> 3, 0.9 -> 9, and exactly 1.0 -> 9 too
    # (MIN keeps it in the last range instead of making an 11th).
    # The feature name goes into the SQL as a column name, and column names can't use ? marks.
    # That's safe here only because FastAPI already limited feature to the 7 names above.
    bucket = f"MIN(CAST(t.{feature} * {BUCKETS} AS INTEGER), {BUCKETS - 1})"
    if genre is None:
        # All genres: use tracks alone, so a song listed under 3 genres counts once.
        rows = run_query(
            f"SELECT {bucket} AS bucket, AVG(t.popularity) AS avg_popularity, COUNT(*) AS tracks "
            f"FROM tracks t GROUP BY bucket ORDER BY bucket"
        )
    else:
        rows = run_query(
            f"SELECT {bucket} AS bucket, AVG(t.popularity) AS avg_popularity, COUNT(*) AS tracks "
            f"FROM tracks t JOIN track_genres g ON t.track_id = g.track_id "
            f"WHERE g.genre = ? GROUP BY bucket ORDER BY bucket",
            (genre,),
        )

    # Always send back all 10 ranges, so the chart's x-axis never changes. Empty ranges get
    # tracks 0 and avg_popularity None (null in JSON), which shows up as a gap in the line.
    found = {row["bucket"]: row for row in rows}
    buckets = []
    for index in range(BUCKETS):
        row = found.get(index)
        buckets.append({
            "range": f"{index / BUCKETS:.1f}-{(index + 1) / BUCKETS:.1f}",
            "avg_popularity": round(row["avg_popularity"], 1) if row else None,
            "tracks": row["tracks"] if row else 0,
        })

    result = {"feature": feature, "genre": genre, "buckets": buckets}
    cache.set("popularity", params, result)
    return result
