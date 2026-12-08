from fastapi import APIRouter, Query

from src.cache import cache
from src.database import run_query
from src.routers.genres import parse_genres

router = APIRouter(tags=["mood-map"])

CORNERS = ["upbeat", "intense", "sad", "chill"]


def corner_of(energy, valence):
    """Split at 0.5; exactly 0.5 counts as high."""
    high_energy = energy >= 0.5
    high_valence = valence >= 0.5
    if high_energy and high_valence:
        return "upbeat"
    if high_energy:
        return "intense"
    if not high_valence:
        return "sad"
    return "chill"


@router.get("/mood-map")
def mood_map(
    genres: str = Query(..., min_length=1, description="1 to 4 comma-separated genres, e.g. pop,metal"),
):
    genres = parse_genres(genres, 1, 4)
    params = {"genres": ",".join(genres)}

    cached = cache.get("mood-map", params)
    if cached is not None:
        return cached

    placeholders = ", ".join("?" for _ in genres)
    rows = run_query(
        f"""
        SELECT t.track_name, t.artists, g.genre, t.energy, t.valence
        FROM tracks t JOIN track_genres g ON t.track_id = g.track_id
        WHERE g.genre IN ({placeholders})
        """,
        tuple(genres),
    )

    points = []
    counts = {g: {c: 0 for c in CORNERS} for g in genres}
    for row in rows:
        points.append({
            "track_name": row["track_name"],
            "artists": row["artists"],
            "genre": row["genre"],
            "energy": row["energy"],
            "valence": row["valence"],
        })
        counts[row["genre"]][corner_of(row["energy"], row["valence"])] += 1

    corners = []
    for genre in genres:
        total = sum(counts[genre].values())
        entry = {"genre": genre, "tracks": total}
        for c in CORNERS:
            entry[c] = round(100 * counts[genre][c] / total, 1) if total else 0.0
        corners.append(entry)

    result = {"genres": genres, "points": points, "corners": corners}
    cache.set("mood-map", params, result)
    return result
