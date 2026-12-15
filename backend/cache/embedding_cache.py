import math
import logging

from backend.cache.redis_cache import (
    generate_cache_key,
    get_cache,
    set_cache
)


logger = logging.getLogger(__name__)


def cached_query_embedding(embeddings, query):

    model = embeddings.model

    dimensions = (
        getattr(embeddings, "dimensions", None)
        or 1536
    )

    cache_key = generate_cache_key(
        namespace="embedding",
        data={
            "model": model,
            "dimensions": dimensions,
            "query": query
        }
    )

    cached_vector = get_cache(cache_key)

    if (
        isinstance(cached_vector, list)
        and len(cached_vector) == dimensions
        and all(
            isinstance(value, (int, float))
            and math.isfinite(value)
            for value in cached_vector
        )
    ):

        logger.info("Reusing cached embedding")

        return cached_vector

    logger.info("Generating new embedding")

    vector = embeddings.embed_query(query)

    set_cache(cache_key, vector)

    return vector