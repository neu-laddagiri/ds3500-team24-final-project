# DS 3500 Final Project: Team 24

TODO: app name and one sentence on what it does.

**Team:** Lokesh Addagiri, Linfeng Feng, Avi Escobedo
**Track:** TODO (Visualization or ML)

## What it does

TODO: who the app is for and what question it helps them answer.

## How it works

The Streamlit app sends HTTP requests to our FastAPI server. FastAPI checks the cache first. On a miss, it queries SQLite, caches the result, and sends JSON back for Streamlit to display.

```
Streamlit page  ->  FastAPI endpoint  ->  cache (fakeredis)  ->  SQLite (data/app.db)
```

## Features

| Member | Feature | What a user can do | Branch | Test |
|---|---|---|---|---|
| Lokesh Addagiri | TODO | TODO | TODO | TODO |
| Linfeng Feng | TODO | TODO | TODO | TODO |
| Avi Escobedo | TODO | TODO | TODO | TODO |

## Setup

Windows (PowerShell), from the project folder:

```
python -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

Mac: use `python3 -m venv venv`, then activate with `source venv/bin/activate`.

## Get the data

TODO: where to download it, where to put it (`data/raw/`), and the command that loads it into `data/app.db`.

## Run the app

Use two terminals, both in the project folder with the venv activated.

1. Start the API: `uvicorn src.main:app --reload`, then open http://127.0.0.1:8000/docs to try the endpoints.
2. Start the app: `streamlit run frontend/Home.py`. It opens in your browser.

## Run the tests

```
pytest
```

## Caching

- **What's cached:** TODO: each feature endpoint's response.
- **Key:** the endpoint name plus every request parameter, sorted, e.g. `summary:group=A|limit=10`. Different parameters get different entries.
- **Expiry:** entries expire after `cache.ttl_seconds` in `config/config.yaml` (300 seconds). The data doesn't change while the app runs, so a TTL is all we need.

## Adding your feature

1. Start from the latest main: `git checkout main`, `git pull origin main`, then `git checkout -b feature/your-feature`.
2. Endpoint: copy `src/routers/feature_template.py` to `src/routers/your_feature.py` and add its two lines to `src/main.py`.
3. Page: copy `frontend/page_template.py` to `frontend/pages/1_Your_Feature.py`.
4. Test: add `tests/test_your_feature.py` (see `tests/test_system.py` for examples).
5. Push your branch, open a pull request into main, and have a teammate review it before merging.
6. Fill in your row in the Features table above.

## Project structure

```
config/config.yaml       shared settings (database path, cache TTL, API address)
data_pipeline/           MP1 cleaning functions
scripts/                 data loading script
src/main.py              creates the FastAPI app and plugs in each feature
src/database.py          SQLite helpers
src/cache.py             fakeredis response cache
src/routers/             one endpoint file per feature
frontend/Home.py         Streamlit home page
frontend/pages/          one Streamlit page per feature
frontend/api_client.py   how pages call the API
tests/                   one test file per feature
fixtures/                tiny sample data for tests
data/                    real dataset and SQLite file (not committed)
```
