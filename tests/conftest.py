import pytest

from unittest.mock import MagicMock


@pytest.fixture
def valid_question():

    return "What is our refund policy?"


@pytest.fixture
def sample_evidence():

    return [
        "Customers may request a refund within 14 calendar days."
    ]


@pytest.fixture
def sample_answer():

    return "Customers can request a refund within 14 days."


@pytest.fixture
def mock_llm():

    return MagicMock()


@pytest.fixture
def engineering_employee():

    return {
        "user_id": "test-engineering-user",
        "department": "engineering",
        "owner_id": "test-engineering-user:engineering"
    }


@pytest.fixture
def hr_employee():

    return {
        "user_id": "test-hr-user",
        "department": "hr",
        "owner_id": "test-hr-user:hr"
    }