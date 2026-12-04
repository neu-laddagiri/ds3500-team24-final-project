"""Loads the Spotify Tracks CSV into SQLite.

Run from the project folder (with the venv active):   python -m scripts.load_data

It reads data/raw/spotify_tracks.csv, cleans it (logging every step), and writes two
tables to data/app.db:
    tracks        one row per song (name, artists, popularity, audio features)
    track_genres  one row per song-genre pair (the same song is often in several genres)
"""
import logging
import sqlite3
from pathlib import Path

from data_pipeline.data_loaders import load_csv
from data_pipeline.data_processor import handle_missing, remove_duplicates
from data_pipeline.data_validator import validate_dataframe
from src.config import CONFIG, project_path, setup_logging

logger = logging.getLogger("load_data")

# The seven audio features that Spotify scores from 0 to 1.
AUDIO_FEATURES = ["danceability", "energy", "valence", "acousticness",
                  "instrumentalness", "speechiness", "liveness"]
TRACK_COLUMNS = ["track_id", "track_name", "artists", "album_name", "popularity",
                 "duration_ms", "explicit", *AUDIO_FEATURES, "tempo", "loudness"]
NEEDED_COLUMNS = TRACK_COLUMNS + ["track_genre"]
NUMERIC_COLUMNS = ["popularity", "duration_ms", *AUDIO_FEATURES, "tempo", "loudness"]


def clean(raw):
    """Clean the raw CSV rows with our MP1 functions plus two Spotify-specific steps.
    The result is still one row per song-genre pair."""
    # MP1: every column we need has to exist, and the number columns have to hold numbers
    # (rows with something like "abc" in a number column get dropped).
    df = validate_dataframe(raw, required_columns=NEEDED_COLUMNS, numeric_columns=NUMERIC_COLUMNS)

    # Keeping only the columns we use also drops the CSV's leftover index column.
    df = df[NEEDED_COLUMNS].copy()
    logger.info(f"{len(df)} rows passed validation")

    before = len(df)
    df = handle_missing(df, axis="rows")          # MP1
    logger.info(f"Dropped {before - len(df)} row(s) with missing values")

    before = len(df)
    df = remove_duplicates(df)                    # MP1
    logger.info(f"Dropped {before - len(df)} exact duplicate row(s)")

    before = len(df)
    in_range = df[AUDIO_FEATURES].apply(lambda column: column.between(0, 1)).all(axis=1)
    df = df[in_range].copy()
    logger.info(f"Dropped {before - len(df)} row(s) with an audio feature outside 0-1")

    df["track_genre"] = df["track_genre"].str.strip().str.lower()
    df["explicit"] = df["explicit"].map(lambda value: 1 if str(value).strip().lower() in ("true", "1") else 0)
    logger.info(f"{len(df)} clean rows left")
    return df


def load(csv_path, db_path):
    """Clean the CSV at csv_path and write the tracks and track_genres tables to db_path.
    Returns the counts so callers (and tests) can check them."""
    df = clean(load_csv(Path(csv_path)))          # MP1's CSV loader

    # One row per song: a song listed under 3 genres should only count once.
    tracks = df.drop_duplicates(subset="track_id", keep="first")[TRACK_COLUMNS]
    # One row per song-genre pair: every genre the song belongs to.
    track_genres = (df[["track_id", "track_genre"]]
                    .drop_duplicates()
                    .rename(columns={"track_genre": "genre"}))

    db_path = Path(db_path)
    db_path.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(db_path)
    try:
        tracks.to_sql("tracks", connection, if_exists="replace", index=False)
        track_genres.to_sql("track_genres", connection, if_exists="replace", index=False)
        connection.execute("CREATE UNIQUE INDEX IF NOT EXISTS idx_tracks_track_id ON tracks(track_id)")
        connection.execute("CREATE INDEX IF NOT EXISTS idx_track_genres_genre ON track_genres(genre)")
        connection.execute("CREATE INDEX IF NOT EXISTS idx_track_genres_track_id ON track_genres(track_id)")
        connection.commit()
    finally:
        connection.close()

    counts = {"tracks": len(tracks), "track_genres": len(track_genres),
              "genres": int(track_genres["genre"].nunique())}
    logger.info(f"Saved {counts['tracks']} tracks and {counts['track_genres']} song-genre rows "
                f"({counts['genres']} genres) to {db_path}")
    return counts


def main():
    setup_logging()
    csv_path = project_path(CONFIG["data"]["raw_csv"])
    if not csv_path.exists():
        logger.error(f"Can't find {csv_path}. Download the Spotify Tracks CSV from Kaggle, "
                     "rename it to spotify_tracks.csv, and put it there (see the README).")
        raise SystemExit(1)
    load(csv_path, project_path(CONFIG["database"]["path"]))


if __name__ == "__main__":
    main()
