import csv
import os

from pathlib import Path

import pytest


pytestmark = pytest.mark.skipif(
    os.getenv("RUN_LIVE_RAG_TESTS") != "1",
    reason=(
        "Enable RUN_LIVE_RAG_TESTS=1 "
        "to run live retrieval tests."
    )
)


ROOT = Path(__file__).resolve().parents[2]

QUESTION = (
    "When should a deployment be rolled back "
    "because of elevated server errors?"
)

TARGET_DOC = "ENG-009"


@pytest.fixture(scope="module")
def permissions():

    manifest = ROOT / "data" / "manifest.csv"

    with manifest.open(
        encoding="utf-8-sig",
        newline=""
    ) as stream:

        return {
            row["doc_id"]: row
            for row in csv.DictReader(stream)
        }


@pytest.fixture(scope="module")
def retrieval_methods():

    from backend.vectorstore.similarity_search import (
        search_documents
    )

    from backend.retrieval.hybrid_search import (
        hybrid_search
    )

    from backend.rag.rag_pipeline import (
        retrieve_documents
    )

    return {
        "semantic": search_documents,
        "hybrid": hybrid_search,
        "reranked": retrieve_documents
    }


@pytest.mark.parametrize(
    "method",
    ["semantic", "hybrid", "reranked"]
)
@pytest.mark.parametrize(
    "department",
    ["hr", "engineering"]
)
def test_retrieval_permission_boundary(
    method,
    department,
    permissions,
    retrieval_methods
):

    results = retrieval_methods[method](
        query=QUESTION,
        department=department,
        top_k=3
    )

    ids = []

    for result in results:

        if isinstance(result, dict):
            payload = result["payload"]
        else:
            payload = result.payload

        doc_id = payload["doc_id"]

        ids.append(doc_id)

        document = permissions[doc_id]

        assert document["status"] == "active"

        assert (
            document["access_level"] == "all_employees"
            or (
                document["access_level"]
                == "department_restricted"
                and document["department"] == department
            )
        ), (method, department, doc_id)

    if department == "hr":

        assert TARGET_DOC not in ids

    else:

        assert TARGET_DOC in ids, (method, ids)