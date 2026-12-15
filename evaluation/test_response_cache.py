import time
import logging

from uuid import uuid4

from backend.cache.response_cache import cached_answer


logging.basicConfig(level=logging.INFO)

question = "What is our refund policy?"

owner_id = f"cache-test-{uuid4()}:engineering"


for attempt in range(1, 4):

    start = time.perf_counter()

    response = cached_answer(
        question=question,
        department="engineering",
        owner_id=owner_id
    )

    latency = time.perf_counter() - start

    print(f"\nAttempt: {attempt}")
    print(f"Answer: {response['answer']}")
    print(f"Latency: {latency:.6f} seconds")    