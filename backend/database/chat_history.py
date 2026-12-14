from uuid import uuid4

from fastapi import HTTPException
from sqlalchemy import select

from backend.database.connection import SessionLocal
from backend.database.models import Conversation, Message, utc_now


def get_owned_conversation(db, conversation_id, owner_id):

    conversation = db.get(Conversation, conversation_id)

    if not conversation or conversation.owner_id != owner_id:
        raise HTTPException(
            status_code=404,
            detail="Conversation not found"
        )

    return conversation


def save_conversation(
    question,
    answer,
    sources,
    owner_id,
    conversation_id=None
):

    with SessionLocal() as db:

        if conversation_id is None:

            conversation_id = str(uuid4())

            conversation = Conversation(
                id=conversation_id,
                owner_id=owner_id,
                title=question[:80]
            )

            db.add(conversation)
            db.flush()

        else:

            conversation = get_owned_conversation(
                db, conversation_id, owner_id
            )

        db.add_all([
            Message(
                conversation_id=conversation_id,
                role="user",
                content=question,
                sources=[]
            ),
            Message(
                conversation_id=conversation_id,
                role="assistant",
                content=answer,
                sources=sources
            )
        ])

        conversation.updated_at = utc_now()

        db.commit()

    return conversation_id


def list_conversations(owner_id):

    with SessionLocal() as db:

        conversations = db.scalars(
            select(Conversation)
            .where(Conversation.owner_id == owner_id)
            .order_by(Conversation.updated_at.desc())
        ).all()

        return [
            {
                "id": conversation.id,
                "title": conversation.title
            }
            for conversation in conversations
        ]


def get_messages(conversation_id, owner_id):

    with SessionLocal() as db:

        get_owned_conversation(
            db, conversation_id, owner_id
        )

        messages = db.scalars(
            select(Message)
            .where(Message.conversation_id == conversation_id)
            .order_by(Message.id)
        ).all()

        return [
            {
                "id": str(message.id),
                "role": message.role,
                "content": message.content,
                "sources": message.sources
            }
            for message in messages
        ]