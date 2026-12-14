import os
import json

from pathlib import Path
from dotenv import load_dotenv
from qdrant_client import QdrantClient, models


load_dotenv()

COLLECTION_NAME = os.getenv(
    "QDRANT_COLLECTION", "nexora_knowledge_base"
)

client = QdrantClient(
    url=os.getenv("QDRANT_URL", "http://localhost:6333")
)


def create_collection():

    if not client.collection_exists(COLLECTION_NAME):

        client.create_collection(
            collection_name=COLLECTION_NAME,
            vectors_config=models.VectorParams(
                size=1536,
                distance=models.Distance.COSINE
            )
        )

        print("Collection created successfully")

    else:
        print("Collection already exists")


def upload_embeddings():

    input_path = Path("data/processed/embeddings.jsonl")

    points = []

    with input_path.open("r", encoding="utf-8") as file:

        for line in file:

            if not line.strip():
                continue

            record = json.loads(line)

            if record["embedding_model"] != "text-embedding-3-small":
                raise ValueError("Unexpected embedding model")

            if len(record["embedding"]) != 1536:
                raise ValueError("Invalid vector dimensions")

            point = models.PointStruct(
                id=record["chunk_id"],
                vector=record["embedding"],
                payload={
                    "text": record["text"],
                    **record["metadata"],
                    "embedding_model": record["embedding_model"]
                }
            )

            points.append(point)

    if not points:
        raise ValueError("No embeddings found")

    client.upsert(
        collection_name=COLLECTION_NAME,
        points=points,
        wait=True
    )

    count = client.count(
        collection_name=COLLECTION_NAME,
        exact=True
    ).count

    print(f"Points uploaded: {len(points)}")
    print(f"Total stored points: {count}")


if __name__ == "__main__":

    create_collection()
    upload_embeddings()