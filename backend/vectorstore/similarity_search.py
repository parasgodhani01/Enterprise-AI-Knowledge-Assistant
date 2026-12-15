from langchain_openai import OpenAIEmbeddings
from qdrant_client import models

from backend.vectorstore.qdrant_store import (
    client,
    COLLECTION_NAME
)

from backend.cache.embedding_cache import (
    cached_query_embedding
)

embedding_model = OpenAIEmbeddings(
    model="text-embedding-3-small",
    dimensions=1536
)


def search_documents(query, department, top_k=3):

    query_vector = cached_query_embedding(
                                    embedding_model,
                                    query
              )
    access_filter = models.Filter(
        should=[
            models.FieldCondition(
                key="access_level",
                match=models.MatchValue(
                    value="all_employees"
                )
            ),
            models.Filter(
                must=[
                    models.FieldCondition(
                        key="access_level",
                        match=models.MatchValue(
                            value="department_restricted"
                        )
                    ),
                    models.FieldCondition(
                        key="department",
                        match=models.MatchValue(
                            value=department
                        )
                    )
                ]
            )
        ]
    )

    results = client.query_points(
        collection_name=COLLECTION_NAME,
        query=query_vector,
        query_filter=access_filter,
        limit=top_k,
        with_payload=True
    ).points

    return results


if __name__ == "__main__":

    query = input("Enter your question: ")

    results = search_documents(
        query=query,
        department="engineering"
    )

    for result in results:

        print("\nScore:", round(result.score, 4))
        print("Document:", result.payload["title"])
        print("Page:", result.payload["page"])
        print("Department:", result.payload["department"])
        print("Text:", result.payload["text"])