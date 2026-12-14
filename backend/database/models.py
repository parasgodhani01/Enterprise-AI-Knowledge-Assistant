from datetime import datetime, timezone
from uuid import uuid4

from sqlalchemy import (
    Column, String, Integer, Text,
    DateTime, ForeignKey, JSON
)

from backend.database.connection import Base, engine


def utc_now():
    return datetime.now(timezone.utc)


class Conversation(Base):

    __tablename__ = "conversations"

    id = Column(
        String(36),
        primary_key=True,
        default=lambda: str(uuid4())
    )

    owner_id = Column(String(100), nullable=False, index=True)

    title = Column(String(200), nullable=False)

    updated_at = Column(
        DateTime(timezone=True),
        default=utc_now,
        nullable=False
    )


class Message(Base):

    __tablename__ = "messages"

    id = Column(Integer, primary_key=True, autoincrement=True)

    conversation_id = Column(
        String(36),
        ForeignKey("conversations.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )

    role = Column(String(20), nullable=False)

    content = Column(Text, nullable=False)

    sources = Column(JSON, default=list, nullable=False)

    created_at = Column(
        DateTime(timezone=True),
        default=utc_now
    )


if __name__ == "__main__":

    Base.metadata.create_all(bind=engine)

    print("Database tables created successfully")