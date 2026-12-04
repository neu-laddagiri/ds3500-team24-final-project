"""GET /genres, plus parse_genres, the helper every genre-based feature uses to check its input."""
from fastapi import APIRouter, HTTPException

from src.cache import cache
from src.database import run_query

router = APIRouter(tags=["genres"])


def all_genres():
    """Every genre in the database, alphabetical."""
    rows = run_query("SELECT DISTINCT genre FROM track_genres ORDER BY genre")
    return [row["genre"] for row in rows]


def parse_genres(raw, min_count, max_count):
    """Turn "Pop, metal" into ["metal", "pop"]: trimmed, lowercase, no repeats, and sorted.

    Sorting matters for caching: it makes "pop,metal" and "metal,pop" the same request.
    Raises a 422 if the number of genres is out of range, and a 404 naming any genre
    that isn't in the database.
    """
    genres = sorted({genre.strip().lower() for genre in raw.split(",") if genre.strip()})
    if not min_count <= len(genres) <= max_count:
        raise HTTPException(
            status_code=422,
            detail=f"Pick {min_count} to {max_count} genres (you picked {len(genres)})",
        )
    known = set(all_genres())
    unknown = [genre for genre in genres if genre not in known]
    if unknown:
        raise HTTPException(status_code=404, detail=f"Unknown genre(s): {', '.join(unknown)}")
    return genres


@router.get("/genres")
def list_genres():
    """Every genre, alphabetical. The Streamlit pages use this for their genre pickers."""
    cached = cache.get("genres", {})
    if cached is not None:
        return cached
    result = {"genres": all_genres()}
    cache.set("genres", {}, result)
    return result
