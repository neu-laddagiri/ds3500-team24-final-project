"""Tests for the shared setup: health check, table list, error handling, and the cache.
Each feature gets its own test file (tests/test_<your_feature>.py)."""
from src.cache import cache


def test_health_with_database(client, temp_db):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok", "database_loaded": True}


def test_health_without_database(client, missing_db):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok", "database_loaded": False}


def test_tables_lists_each_table_and_row_count(client, temp_db):
    response = client.get("/tables")
    assert response.status_code == 200
    assert response.json() == {"tables": [{"table": "sample", "rows": 3}]}


def test_tables_without_database_returns_503(client, missing_db):
    response = client.get("/tables")
    assert response.status_code == 503
    assert "load script" in response.json()["detail"]


def test_unknown_path_returns_404(client):
    assert client.get("/no-such-page").status_code == 404


def test_every_response_gets_a_request_id(client, temp_db):
    response = client.get("/health")
    assert len(response.headers["X-Request-ID"]) == 8


def test_crash_becomes_clean_500_with_request_id(client, monkeypatch):
    def broken():
        raise RuntimeError("something broke")

    monkeypatch.setattr("src.routers.system.list_tables", broken)
    response = client.get("/tables")
    assert response.status_code == 500
    assert response.json() == {
        "detail": "Internal server error",
        "request_id": response.headers["X-Request-ID"],
    }


def test_cache_key_includes_params_in_any_order():
    key = cache.make_key("summary", {"group": "A", "limit": 10})
    same_params_other_order = cache.make_key("summary", {"limit": 10, "group": "A"})
    different_group = cache.make_key("summary", {"group": "B", "limit": 10})
    assert key == "summary:group=A|limit=10"
    assert key == same_params_other_order
    assert key != different_group


def test_cache_miss_then_hit_with_ttl():
    params = {"group": "A", "window": 5}
    assert cache.get("trend", params) is None                    # miss
    cache.set("trend", params, {"points": [1, 2, 3]})
    assert cache.get("trend", params) == {"points": [1, 2, 3]}   # hit
    seconds_left = cache.client.ttl(cache.make_key("trend", params))
    assert 0 < seconds_left <= cache.ttl                         # it will expire


def test_invalidate_clears_only_that_endpoint():
    cache.set("trend", {"group": "A"}, {"a": 1})
    cache.set("summary", {"group": "B"}, {"b": 2})
    cache.invalidate("trend")
    assert cache.get("trend", {"group": "A"}) is None
    assert cache.get("summary", {"group": "B"}) == {"b": 2}
