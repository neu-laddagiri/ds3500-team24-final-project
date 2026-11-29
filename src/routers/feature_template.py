"""TEMPLATE for a feature endpoint. To start your feature:

1. Copy this file to src/routers/<your_feature>.py
2. In src/main.py add:   from src.routers import <your_feature>
                         app.include_router(<your_feature>.router)
3. Swap in your real path, parameters, table, and columns.

This file isn't plugged into the app, so it does nothing until you copy it.
"""
from fastapi import APIRouter, HTTPException, Query

from src.cache import cache
from src.database import run_query

router = APIRouter(tags=["my-feature"])


@router.get("/my-feature")
def my_feature(
    name: str = Query(..., min_length=1, description="Example required text input"),
    limit: int = Query(10, ge=1, le=100, description="Example number input with limits"),
):
    # FastAPI checks the inputs first: a missing name or a limit of 500 gets a 422 automatically.
    params = {"name": name, "limit": limit}

    # 1) Same request as before? Send back the cached answer.
    cached = cache.get("my-feature", params)
    if cached is not None:
        return cached

    # 2) Otherwise ask SQLite. User input goes in through the ? marks, never pasted into the SQL.
    rows = run_query("SELECT * FROM my_table WHERE name = ? LIMIT ?", (name, limit))
    if not rows:
        raise HTTPException(status_code=404, detail=f"No results for '{name}'")

    # 3) Build the response, cache it, and send it back.
    result = {"name": name, "count": len(rows), "rows": rows}
    cache.set("my-feature", params, result)
    return result
