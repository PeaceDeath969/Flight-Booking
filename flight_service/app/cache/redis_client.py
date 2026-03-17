import json
import os

from redis.sentinel import Sentinel

REDIS_SENTINEL_HOST = os.getenv("REDIS_SENTINEL_HOST", "redis-sentinel")
REDIS_SENTINEL_PORT = int(os.getenv("REDIS_SENTINEL_PORT", "26379"))
REDIS_SENTINEL_MASTER_NAME = os.getenv("REDIS_SENTINEL_MASTER_NAME", "mymaster")
CACHE_TTL_SECONDS = int(os.getenv("FLIGHT_CACHE_TTL_SECONDS", "300"))

sentinel = Sentinel(
    [(REDIS_SENTINEL_HOST, REDIS_SENTINEL_PORT)],
    socket_timeout=0.5,
)

redis_client = sentinel.master_for(
    REDIS_SENTINEL_MASTER_NAME,
    socket_timeout=0.5,
    decode_responses=True,
)


def get_json(key: str):
    value = redis_client.get(key)
    if value is None:
        print(f"cache miss key={key}", flush=True)
        return None
    print(f"cache hit key={key}", flush=True)
    return json.loads(value)


def set_json(key: str, value, ttl: int = CACHE_TTL_SECONDS):
    redis_client.setex(key, ttl, json.dumps(value))
    print(f"cache set key={key} ttl={ttl}", flush=True)


def delete_key(key: str):
    redis_client.delete(key)
    print(f"cache invalidate key={key}", flush=True)
