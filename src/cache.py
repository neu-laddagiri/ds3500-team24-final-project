"""Caches API responses with fakeredis (the fake Redis from class that runs inside Python).

Same idea as the BookCache from class:
- The key includes every request parameter that changes the result, so different
  requests never share an answer.
- Every entry expires after a TTL (cache.ttl_seconds in config/config.yaml), so old
  answers don't stick around.
"""
import json
import logging

import fakeredis

from src.config import CONFIG

logger = logging.getLogger(__name__)


class ResponseCache:
    def __init__(self, ttl_seconds):
        self.client = fakeredis.FakeRedis(decode_responses=True)
        self.ttl = ttl_seconds

    def make_key(self, endpoint, params):
        """Build a key like "summary:group=A|limit=10". The parameters are sorted,
        so the same request always makes the same key."""
        parts = [f"{name}={params[name]}" for name in sorted(params)]
        return f"{endpoint}:" + "|".join(parts)

    def get(self, endpoint, params):
        """Return the cached response, or None if it isn't cached (or has expired)."""
        key = self.make_key(endpoint, params)
        value = self.client.get(key)
        if value is None:
            logger.info(f"Cache MISS: {key}")
            return None
        logger.info(f"Cache HIT: {key}")
        return json.loads(value)

    def set(self, endpoint, params, data):
        """Save a response. It expires after self.ttl seconds."""
        key = self.make_key(endpoint, params)
        self.client.set(key, json.dumps(data), ex=self.ttl)
        logger.info(f"Cached: {key} (expires in {self.ttl}s)")

    def invalidate(self, endpoint=None):
        """Delete cached responses for one endpoint, or everything if no endpoint is
        given. Call this if your feature ever changes the data."""
        if endpoint is None:
            self.client.flushdb()
            logger.info("Cleared the whole cache")
            return
        keys = list(self.client.scan_iter(match=f"{endpoint}:*"))
        if keys:
            self.client.delete(*keys)
        logger.info(f"Cleared {len(keys)} cached entries for {endpoint}")


# The one shared cache the whole app uses.
cache = ResponseCache(ttl_seconds=CONFIG["cache"]["ttl_seconds"])
