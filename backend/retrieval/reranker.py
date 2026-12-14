from dataclasses import dataclass
from functools import lru_cache
from sentence_transformers import CrossEncoder

from backend.retrieval.hybrid_search import hybrid_search


@dataclass
class RankedDocument:

    id: str
    payload: dict
    score: float
    score_type: str = "cross_encoder"


@lru_cache(maxsize=1)
def get_reranker():

    return CrossEncoder(
        "cross-encoder/ms-marco-MiniLM-L6-v2",
        device="cpu"
    )


def rerank_documents(query, candidates, top_k=3):

    if not candidates:
        return []

    model = get_reranker()

    pairs = [
        (query, doc["payload"]["text"])
        for doc in candidates
    ]

    scores = model.predict(pairs)

    ranked_documents = [
        RankedDocument(
            id=doc["id"],
            payload=doc["payload"],
            score=float(score)
        )
        for doc, score in zip(candidates, scores)
    ]

    ranked_documents.sort(
        key=lambda doc: doc.score,
        reverse=True
    )

    return ranked_documents[:top_k]


def retrieve_documents(query, department, top_k=3):

    candidates = hybrid_search(
        query=query,
        department=department,
        top_k=15
    )

    return rerank_documents(
        query,
        candidates,
        top_k=top_k
    )


if __name__ == "__main__":

    query = input("Enter your question: ")

    results = retrieve_documents(
        query,
        department="engineering"
    )

    for result in results:

        print("\nDocument:", result.payload["title"])
        print("Page:", result.payload["page"])
        print("Reranker Score:", result.score)
        print("Text:", result.payload["text"])