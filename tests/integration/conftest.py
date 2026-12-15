from uuid import uuid4

import pytest

from sqlalchemy import text
from sqlalchemy.orm import sessionmaker


@pytest.fixture
def isolated_database(monkeypatch):

    from backend.database import connection
    from backend.database import chat_history
    from backend.database.models import Conversation

    engine = connection.engine

    schema = f"test_{uuid4().hex}"

    with engine.begin() as conn:

        conn.execute(
            text(f'CREATE SCHEMA "{schema}"')
        )

    try:

        isolated_engine = engine.execution_options(
            schema_translate_map={
                None: schema,
                "public": schema
            }
        )

        Conversation.__table__.metadata.create_all(
            bind=isolated_engine
        )

        TestSession = sessionmaker(
            bind=isolated_engine,
            autocommit=False,
            autoflush=False
        )

        monkeypatch.setattr(
            connection,
            "SessionLocal",
            TestSession
        )

        if hasattr(chat_history, "SessionLocal"):

            monkeypatch.setattr(
                chat_history,
                "SessionLocal",
                TestSession
            )

        yield TestSession

    finally:

        with engine.begin() as conn:

            conn.execute(
                text(
                    f'DROP SCHEMA IF EXISTS "{schema}" CASCADE'
                )
            )