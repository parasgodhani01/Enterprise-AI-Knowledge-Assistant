import os
import json
import logging
import hashlib

import redis

from dotenv import load_dotenv
from redis.exceptions import RedisError


load_dotenv()

logger = logging.getLogger(__name__)

CACHE_ENABLED = (
    os.getenv("CACHE_ENABLED", "true").lower() == "true"
)

CACHE_TTL = int(
    os.getenv("CACHE_TTL_SECONDS", "3600")
)

redis_client = redis.from_url(
    os.getenv(
        "REDIS_URL",
        "redis://127.0.0.1:6379/0"
    ),
    decode_responses=True,
    socket_connect_timeout=1,
    socket_timeout=1
)


def generate_cache_key(namespace, data):

    serialized = json.dumps(
        data,
        sort_keys=True,
        ensure_ascii=False
    )

    hashed = hashlib.sha256(
        serialized.encode("utf-8")
    ).hexdigest()

    return f"nexora:v1:{namespace}:{hashed}"


def get_cache(key):

    if not CACHE_ENABLED:
        return None

    try:

        value = redis_client.get(key)

        if value is not None:

            logger.info("Cache HIT: %s", key)

            return json.loads(value)

        logger.info("Cache MISS: %s", key)

        return None

    except (RedisError, ValueError):

        logger.warning("Cache unavailable")

        return None


def set_cache(key, value, ttl=CACHE_TTL):

    if not CACHE_ENABLED:
        return False

    try:

        redis_client.set(
            key,
            json.dumps(value),
            ex=ttl
        )

        return True

    except RedisError:

        logger.warning("Cache write failed")

        return False


def delete_cache(key):

    try:

        redis_client.delete(key)

    except RedisError:

        logger.warning("Cache deletion failed")