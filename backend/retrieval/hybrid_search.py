import re
from collections import defaultdict
from rank_bm25 import BM25Okapi
from qdrant_client import models

from backend.vectorstore.qdrant_store import (
    client,
    COLLECTION_NAME
)
from backend.vectorstore.similarity_search import embedding_model


def tokenize(text):
    return re.findall(r"\b\w+\b", text.lower())


def build_access_filter(department):

    return models.Filter(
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


def load_authorized_documents(access_filter):

    documents = []
    offset = None

    while True:

        points, offset = client.scroll(
            collection_name=COLLECTION_NAME,
            scroll_filter=access_filter,
            limit=100,
            offset=offset,
            with_payload=True,
            with_vectors=False
        )

        documents.extend(points)

        if offset is None:
            break

    return documents


def keyword_search(query, documents, top_k=10):

    if not documents:
        return []

    corpus = [
        tokenize(doc.payload["text"])
        for doc in documents
    ]

    query_tokens = tokenize(query)

    if not query_tokens:
        return []

    bm25 = BM25Okapi(corpus)

    scores = bm25.get_scores(query_tokens)

    ranked = sorted(
        range(len(scores)),
        key=lambda i: scores[i],
        reverse=True
    )

    matched = [
        documents[i]
        for i in ranked
        if set(query_tokens).intersection(corpus[i])
    ]

    return matched[:top_k]


def hybrid_search(query, department, top_k=15):

    access_filter = build_access_filter(department)

    # Semantic search
    query_vector = embedding_model.embed_query(query)

    semantic_results = client.query_points(
        collection_name=COLLECTION_NAME,
        query=query_vector,
        query_filter=access_filter,
        limit=10,
        with_payload=True
    ).points

    # Keyword search
    documents = load_authorized_documents(access_filter)

    keyword_results = keyword_search(
        query, documents, top_k=10
    )

    # Reciprocal Rank Fusion
    scores = defaultdict(float)
    unique_documents = {}

    for results in [semantic_results, keyword_results]:

        for rank, document in enumerate(results, start=1):

            doc_id = str(document.id)

            scores[doc_id] += 1 / (60 + rank)

            unique_documents[doc_id] = document

    ranked_ids = sorted(
        scores,
        key=scores.get,
        reverse=True
    )

    return [
        {
            "id": doc_id,
            "payload": unique_documents[doc_id].payload,
            "rrf_score": scores[doc_id]
        }
        for doc_id in ranked_ids[:top_k]
    ]


if __name__ == "__main__":

    query = input("Enter your question: ")

    results = hybrid_search(
        query, department="engineering"
    )

    for result in results:

        print("\nDocument:", result["payload"]["title"])
        print("Page:", result["payload"]["page"])
        print("RRF Score:", result["rrf_score"])