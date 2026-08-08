import redis
import json
import hashlib
from backend.core.config import REDIS_URL, REDIS_TTL

# Single Redis connection — reused across all requests
_redis_client = None

def get_redis() -> redis.Redis:
    global _redis_client
    if _redis_client is None:
        _redis_client = redis.from_url(REDIS_URL, decode_responses=True)
    return _redis_client


def make_cache_key(prefix: str, params: dict) -> str:
    """
    Create a deterministic cache key from simulation parameters.
    Hashes the params dict so key length is always fixed.

    Example:
      prefix = "sim"
      params = {"temp_offset": 5.0, "humidity": 70, "model_version": "1.0.0"}
      → "sim:a3f4b2c1d5e6..."
    """
    # Sort keys for determinism — same params always produce same hash
    params_str = json.dumps(params, sort_keys=True)
    params_hash = hashlib.md5(params_str.encode()).hexdigest()
    return f"{prefix}:{params_hash}"


def cache_get(key: str):
    """
    Retrieve a cached value.
    Returns parsed dict if found, None if miss or Redis unavailable.
    """
    try:
        client = get_redis()
        value  = client.get(key)
        if value:
            return json.loads(value)
        return None
    except Exception as e:
        # Never let cache failure break the request
        print(f"Redis GET failed (key={key}): {e}")
        return None


def cache_set(key: str, value: dict, ttl: int = REDIS_TTL) -> bool:
    """
    Store a value in cache.
    Returns True on success, False on failure.
    TTL defaults to 15 minutes.
    """
    try:
        client = get_redis()
        client.setex(key, ttl, json.dumps(value))
        return True
    except Exception as e:
        print(f"Redis SET failed (key={key}): {e}")
        return False


def cache_ping() -> bool:
    """Health check — is Redis reachable?"""
    try:
        return get_redis().ping()
    except Exception:
        return False