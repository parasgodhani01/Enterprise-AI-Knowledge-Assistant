from unittest.mock import Mock

import pytest

from fastapi.testclient import TestClient

from backend.auth.security import Employee


@pytest.fixture
def conversation_api(
    isolated_database,
    monkeypatch
):

    from backend import main

    employee = Employee(
        user_id="employee-a",
        department="engineering"
    )

    main.app.dependency_overrides[
        main.get_current_user
    ] = lambda: employee

    mock_answer = Mock(
        side_effect=lambda *args, **kwargs: {
            "answer": "Customers have 14 days.",
            "sources": []
        }
    )

    mock_rewrite = Mock(
        return_value="What is the refund processing time?"
    )

    monkeypatch.setattr(
        main,
        "cached_answer",
        mock_answer
    )

    monkeypatch.setattr(
        main,
        "rewrite_question",
        mock_rewrite
    )

    client = TestClient(main.app)

    def switch_user(user_id, department):

        new_employee = Employee(
            user_id=user_id,
            department=department
        )

        main.app.dependency_overrides[
            main.get_current_user
        ] = lambda: new_employee

    try:

        yield client, switch_user, mock_answer, mock_rewrite

    finally:

        main.app.dependency_overrides.pop(
            main.get_current_user,
            None
        )

        client.close()


def create_chat(client):

    response = client.post(
        "/chat",
        json={
            "question": "What is our refund policy?"
        }
    )

    assert response.status_code == 200, response.text

    return response.json()["conversation_id"]


# TEST 1: New conversation creation

def test_create_chat(conversation_api):

    client, _, mock_answer, _ = conversation_api

    conversation_id = create_chat(client)

    assert conversation_id is not None

    mock_answer.assert_called_once()

    assert (
        mock_answer.call_args.kwargs["department"]
        == "engineering"
    )

    assert (
        mock_answer.call_args.kwargs["owner_id"]
        == "employee-a:engineering"
    )


# TEST 2: Follow-up conversation

def test_followup_chat(conversation_api):

    client, _, mock_answer, mock_rewrite = conversation_api

    conversation_id = create_chat(client)

    response = client.post(
        "/chat",
        json={
            "question": "How long does it take?",
            "conversation_id": conversation_id
        }
    )

    assert response.status_code == 200, response.text

    assert (
        response.json()["conversation_id"]
        == conversation_id
    )

    assert mock_answer.call_count == 2

    assert mock_rewrite.called

    assert (
        mock_answer.call_args.kwargs["conversation_id"]
        == conversation_id
    )


# TEST 3: Read owned conversation

def test_read_owned_conversation(conversation_api):

    client, _, _, _ = conversation_api

    conversation_id = create_chat(client)

    response = client.get(
        f"/conversations/{conversation_id}"
    )

    assert response.status_code == 200


# TEST 4: Another employee cannot read history

def test_cross_employee_read(conversation_api):

    client, switch_user, _, _ = conversation_api

    conversation_id = create_chat(client)

    switch_user(
        "employee-b",
        "engineering"
    )

    response = client.get(
        f"/conversations/{conversation_id}"
    )

    assert response.status_code in (403, 404)


# TEST 5: Another employee cannot append messages

def test_cross_employee_write(conversation_api):

    client, switch_user, mock_answer, _ = conversation_api

    conversation_id = create_chat(client)

    switch_user(
        "employee-b",
        "engineering"
    )

    response = client.post(
        "/chat",
        json={
            "question": "Show me previous information",
            "conversation_id": conversation_id
        }
    )

    assert response.status_code in (403, 404)

    # Authorization must happen before generation

    assert mock_answer.call_count == 1


# TEST 6: Department change isolates history

def test_department_change_isolation(conversation_api):

    client, switch_user, _, _ = conversation_api

    conversation_id = create_chat(client)

    switch_user(
        "employee-a",
        "hr"
    )

    response = client.get(
        f"/conversations/{conversation_id}"
    )

    assert response.status_code in (403, 404)