# Vibe Check

A Spotify genre explorer for music listeners and playlist makers. It answers three questions: what's the mood of a genre, how do genres compare in how they sound, and which audio traits go with more popular songs?

**Team 24:** Lokesh Addagiri, Linfeng Feng, Avi Escobedo
**Track:** Interactive Visualization

## How it works

The Streamlit app sends HTTP requests to our FastAPI server. FastAPI checks the cache first. On a miss, it queries SQLite, caches the result, and sends JSON back for Streamlit to display.

```
Streamlit page  ->  FastAPI endpoint  ->  cache (fakeredis)  ->  SQLite (data/app.db)
```

## Features

| Member | Feature | What a user can do | Branch | PR | Test |
|---|---|---|---|---|---|
| Lokesh Addagiri | Popularity Explorer | Pick an audio trait (and optionally a genre) and see the average popularity of songs from least to most of that trait, with song counts for each range | `feature/popularity` | [#3](https://github.com/neu-laddagiri/ds3500-team24-final-project/pull/3), [#4](https://github.com/neu-laddagiri/ds3500-team24-final-project/pull/4) | `tests/test_popularity.py` |
| Linfeng Feng | Mood Map | Pick 1 to 4 genres and see where their songs fall on energy vs. happiness | `feature/mood-map` | [#8](https://github.com/neu-laddagiri/ds3500-team24-final-project/pull/8) | `tests/test_mood_map.py` |
| Avi Escobedo | Genre Profile | Pick 2 to 4 genres and compare their average audio features (danceability, energy, valence, and more) and average tempo side by side, with track counts | `feature/genre-profile` | [#5](https://github.com/neu-laddagiri/ds3500-team24-final-project/pull/5) | `tests/test_genre_profile.py` |

Shared groundwork, which the three features are built on:

- [#1](https://github.com/neu-laddagiri/ds3500-team24-final-project/pull/1) Project setup (Lokesh): the FastAPI app with request logging and error handling, SQLite helpers, the response cache, the Streamlit home page, and the setup tests.
- [#2](https://github.com/neu-laddagiri/ds3500-team24-final-project/pull/2) Data pipeline (Lokesh): the load script (reusing our MP1 cleaning functions), the 22-row test sample and `music_db` fixture, `GET /genres`, and a starter file for each feature with the plan we agreed on.

## Endpoints

| Endpoint | What it returns |
|---|---|
| `GET /health` | Whether the API is running and the database is loaded |
| `GET /tables` | Each table in SQLite and its row count |
| `GET /genres` | Every genre, alphabetical |
| `GET /mood-map?genres=pop,metal` | Each song's energy and valence, plus the percent of each genre in each mood corner (1 to 4 genres) |
| `GET /genre-profile?genres=pop,metal,jazz` | Each genre's average audio features and tempo (2 to 4 genres) |
| `GET /popularity?feature=danceability&genre=pop` | Average popularity across 10 ranges of one audio feature (genre is optional) |

Bad input gets a 422, a genre that doesn't exist gets a 404, and if the database hasn't been loaded yet, the data endpoints return a 503.

## Setup

Windows (PowerShell), from the project folder:

```
python -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

Mac: use `python3 -m venv venv`, then activate with `source venv/bin/activate`.

## Get the data

1. Download the [Spotify Tracks Dataset](https://www.kaggle.com/datasets/maharshipandya/-spotify-tracks-dataset) from Kaggle (you need a free account).
2. Unzip it, rename the CSV inside to `spotify_tracks.csv`, and put it at `data/raw/spotify_tracks.csv` (make the folders if needed). The `data/` folder is gitignored, so the dataset never gets committed.
3. Load it into SQLite (from the project folder, with the venv activated):

```
python -m scripts.load_data
```

This creates `data/app.db` and logs every cleaning step. If the API is running, restart it afterward so the cache starts fresh.

### What the load script does

It reuses our MP1 cleaning functions from `data_pipeline/`:

1. Reads the CSV and checks that every column we need is there and that the number columns really hold numbers (MP1's `load_csv` and `validate_dataframe`).
2. Keeps only the columns we use, which also drops the CSV's leftover index column.
3. Drops rows with missing values, then exact duplicate rows (MP1's `handle_missing` and `remove_duplicates`).
4. Drops rows where any of the seven 0-1 audio features is outside 0-1.
5. Stores `explicit` as 1 or 0.
6. Splits the data into two tables:
   - `tracks`: one row per song (name, artists, popularity, and audio features)
   - `track_genres`: one row per song-genre pair

The same song is often listed under several genres. One row per song in `tracks` means a song counts once when we look across all genres, while `track_genres` still lists every genre it belongs to.

## Run the app

Use two terminals, both in the project folder with the venv activated.

1. Start the API: `uvicorn src.main:app --reload`, then open http://127.0.0.1:8000/docs to try the endpoints.
2. Start the app: `streamlit run frontend/Home.py`. It opens in your browser.

## Run the tests

```
pytest
```

The tests use the 22-row sample in `fixtures/sample_tracks.csv`, so they don't need the real dataset.

## Caching

- **What's cached:** the responses from `/genres`, `/mood-map`, `/genre-profile`, and `/popularity`.
- **Key:** the endpoint name plus every request parameter, sorted, e.g. `popularity:feature=danceability|genre=pop`. Genre lists are sorted too, so `pop,metal` and `metal,pop` share one entry (`mood-map:genres=metal,pop`), while different parameters always get different entries.
- **Expiry:** entries expire after `cache.ttl_seconds` in `config/config.yaml` (300 seconds). The API never changes the data (only the load script does), so a TTL is all we need. The cache lives inside the running API, so restarting the API also clears it.
- **Seeing it work:** the API terminal logs `Cache MISS` the first time a request comes in and `Cache HIT` when the same request repeats.
- **Checking the expiry:** `test_cached_answer_expires_after_the_ttl` shortens the TTL to 1 second and checks that the next request goes back to SQLite. To see it live, set `ttl_seconds` to something short like 30 in `config/config.yaml`, restart the API, and repeat a request after it runs out.

## Limitations

- Popularity is a snapshot from when the dataset was collected, not live.
- The audio features are Spotify's own estimates, and Spotify stopped letting new apps pull them in late 2024, so the data can't be refreshed with newer songs.
- Each genre has about 1,000 songs, so it's a sample. The genres are also Spotify's own labels, and one song can have several.
- The Genre Profile compares averages, which hide the spread inside a genre: two genres can have the same average energy and still feel very different.
- The Popularity Explorer shows patterns, not causes, and ranges with only a few songs are noisy (the page shows the song count for each range for that reason).

## Adding your feature

1. Start from the latest main: `git checkout main`, `git pull origin main`, then `git checkout -b feature/your-feature`.
2. Endpoint: build it in your starter file in `src/routers/`. The plan we agreed on is at the top of the file, and it's already plugged into `src/main.py`. Copy the pattern from `src/routers/feature_template.py`.
3. Page: copy `frontend/page_template.py` to `frontend/pages/<number>_<Name>.py`.
4. Test: add `tests/test_your_feature.py` and use the `music_db` fixture (see `tests/test_data_load.py` for examples).
5. Push your branch, open a pull request into main, and have a teammate review it before merging.
6. Fill in your row in the Features table above.

## Project structure

```
config/config.yaml        shared settings (database path, data path, cache TTL, API address)
data_pipeline/            MP1 cleaning functions
scripts/load_data.py      cleans the Kaggle CSV and loads it into SQLite
src/main.py               creates the FastAPI app and plugs in every router
src/database.py           SQLite helpers
src/cache.py              fakeredis response cache
src/routers/              one endpoint file per feature, plus genres.py and system.py
frontend/Home.py          Streamlit home page
frontend/pages/           one Streamlit page per feature
frontend/api_client.py    how pages call the API
tests/                    one test file per feature, plus the shared fixtures in conftest.py
fixtures/                 22-row sample of the data for tests
data/                     real dataset and SQLite file (not committed)
```
