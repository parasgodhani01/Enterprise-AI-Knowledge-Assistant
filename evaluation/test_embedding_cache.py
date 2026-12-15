import time
import logging

from dotenv import load_dotenv
from langchain_openai import OpenAIEmbeddings

from backend.cache.embedding_cache import (
    cached_query_embedding
)


load_dotenv()

logging.basicConfig(level=logging.INFO)

embeddings = OpenAIEmbeddings(
    model="text-embedding-3-small"
)

question = "What is our refund policy?"


for attempt in range(1, 4):

    start = time.perf_counter()

    vector = cached_query_embedding(
        embeddings,
        question
    )

    latency = time.perf_counter() - start

    print(f"\nAttempt: {attempt}")
    print(f"Dimensions: {len(vector)}")
    print(f"Latency: {latency:.6f} seconds")