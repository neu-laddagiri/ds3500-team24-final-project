"""Endpoints for checking that everything is set up. Feature endpoints go in their own
files in this folder (copy feature_template.py to start one)."""
from fastapi import APIRouter

from src.database import database_exists, list_tables

router = APIRouter(tags=["system"])


@router.get("/health")
def health():
    """Is the API running, and has the database been loaded yet?"""
    return {"status": "ok", "database_loaded": database_exists()}


@router.get("/tables")
def tables():
    """Every table in SQLite and its row count. Handy for checking the load script worked."""
    return {"tables": list_tables()}
