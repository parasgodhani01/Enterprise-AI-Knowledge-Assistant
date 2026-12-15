import pytest

from fastapi import HTTPException

from backend.database.chat_history import (
    save_conversation,
    list_conversations,
    get_messages
)


OWNER_A = "test-user-a:engineering"

OWNER_B = "test-user-b:hr"


def create_conversation(owner_id=OWNER_A):

    return save_conversation(
        question="What is our refund policy?",
        answer="Refund requests are allowed within 14 days.",
        sources=[],
        owner_id=owner_id
    )


# TEST 1: Save conversation

def test_save_conversation(isolated_database):

    conversation_id = create_conversation()

    assert conversation_id is not None


# TEST 2: Save and retrieve messages

def test_get_messages(isolated_database):

    conversation_id = create_conversation()

    messages = get_messages(
        conversation_id=conversation_id,
        owner_id=OWNER_A
    )

    assert len(messages) == 2

    assert messages[0]["role"] == "user"

    assert messages[1]["role"] == "assistant"

    assert messages[0]["content"] == (
        "What is our refund policy?"
    )


# TEST 3: Append follow-up messages

def test_append_conversation(isolated_database):

    conversation_id = create_conversation()

    returned_id = save_conversation(
        question="How long does processing take?",
        answer="Five business days.",
        sources=[],
        owner_id=OWNER_A,
        conversation_id=conversation_id
    )

    assert str(returned_id) == str(conversation_id)

    messages = get_messages(
        conversation_id=conversation_id,
        owner_id=OWNER_A
    )

    assert len(messages) == 4

    assert messages[-1]["content"] == (
        "Five business days."
    )


# TEST 4: Conversation list isolation

def test_conversation_list_isolation(isolated_database):

    id_a = create_conversation(OWNER_A)

    id_b = create_conversation(OWNER_B)

    conversations = list_conversations(
        owner_id=OWNER_A
    )

    ids = [
        str(conversation["id"])
        for conversation in conversations
    ]

    assert str(id_a) in ids

    assert str(id_b) not in ids


# TEST 5: Unauthorized conversation read

def test_unauthorized_read(isolated_database):

    conversation_id = create_conversation(OWNER_A)

    with pytest.raises(HTTPException) as error:

        get_messages(
            conversation_id=conversation_id,
            owner_id=OWNER_B
        )

    assert error.value.status_code in (403, 404)


# TEST 6: Unauthorized conversation modification

def test_unauthorized_write(isolated_database):

    conversation_id = create_conversation(OWNER_A)

    with pytest.raises(HTTPException) as error:

        save_conversation(
            question="Unauthorized message",
            answer="Unauthorized answer",
            sources=[],
            owner_id=OWNER_B,
            conversation_id=conversation_id
        )

    assert error.value.status_code in (403, 404)

    messages = get_messages(
        conversation_id=conversation_id,
        owner_id=OWNER_A
    )

    assert len(messages) == 2


# TEST 7: Citation persistence

def test_sources_are_saved(isolated_database):

    sources = [
        {
            "doc_id": "TEST-001",
            "title": "Test Refund Policy",
            "page": 1,
            "score": 0.95,
            "score_type": "similarity"
        }
    ]

    conversation_id = save_conversation(
        question="What is the refund policy?",
        answer="Customers have 14 days.",
        sources=sources,
        owner_id=OWNER_A
    )

    messages = get_messages(
        conversation_id=conversation_id,
        owner_id=OWNER_A
    )

    assert messages[-1]["sources"] == sources