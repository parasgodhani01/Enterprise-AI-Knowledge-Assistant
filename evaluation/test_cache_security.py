import os
import time

from uuid import uuid4
from unittest.mock import patch

from backend.cache import response_cache as rc


question = "What is our refund policy?"

employee_a = f"test-{uuid4()}:engineering"
employee_b = f"test-{uuid4()}:engineering"

permissions = rc.load_permissions()

restricted_doc = next(
    doc_id
    for doc_id, document in permissions.items()
    if document["department"] == "engineering"
    and document["access_level"] == "department_restricted"
    and document["status"] == "active"
)

engineering_response = {
    "answer": "Simulated restricted Engineering answer.",
    "sources": [
        {"doc_id": restricted_doc}
    ]
}

hr_response = {
    "answer": "Insufficient authorized evidence.",
    "sources": []
}


def mock_generate_answer(question, department):

    if department == "engineering":
        return engineering_response

    return hr_response


def run_tests():

    with patch.object(
        rc,
        "generate_answer",
        side_effect=mock_generate_answer
    ) as mock:

        # TEST 1: Same employee

        rc.cached_answer(
            question, "engineering", employee_a
        )

        rc.cached_answer(
            question, "engineering", employee_a
        )

        assert mock.call_count == 1

        print("PASS: Same employee cache hit")


        # TEST 2: Different employee

        rc.cached_answer(
            question, "engineering", employee_b
        )

        assert mock.call_count == 2

        print("PASS: Employee isolation")


        # TEST 3: Different department
        # Same synthetic owner isolates the department key test.

        response = rc.cached_answer(
            question, "hr", employee_a
        )

        assert mock.call_count == 3
        assert response == hr_response

        print("PASS: Department isolation")


        # TEST 4: Follow-up conversation

        rc.cached_answer(
            question,
            "engineering",
            employee_a,
            conversation_id="test-conversation"
        )

        assert mock.call_count == 4

        print("PASS: Conversation cache bypass")


        # TEST 5: Unauthorized cached source

        with patch.object(
            rc,
            "get_cache",
            return_value=engineering_response
        ):

            response = rc.cached_answer(
                question, "hr", employee_a
            )

            assert response == hr_response
            assert mock.call_count == 5

        print("PASS: Unauthorized cache rejection")


        # TEST 6: Cache version changed

        with patch.dict(
            os.environ,
            {"RAG_CACHE_VERSION": str(uuid4())}
        ):

            rc.cached_answer(
                question, "engineering", employee_a
            )

            assert mock.call_count == 6

        print("PASS: Version invalidation")


        # TEST 7: Cache expiration

        expiry_employee = f"test-{uuid4()}:engineering"

        with patch.object(rc, "RESPONSE_TTL", 1):

            rc.cached_answer(
                question, "engineering", expiry_employee
            )

            assert mock.call_count == 7

            time.sleep(1.2)

            rc.cached_answer(
                question, "engineering", expiry_employee
            )

            assert mock.call_count == 8

        print("PASS: Cache expiration")

    print("\nALL 7 CACHE TESTS PASSED")


if __name__ == "__main__":
    run_tests()