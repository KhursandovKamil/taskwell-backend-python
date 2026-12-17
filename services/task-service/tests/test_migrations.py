import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import create_async_engine


@pytest.mark.usefixtures("database_url")
def test_migrations_match_the_models(alembic_config: Config) -> None:
    command.check(alembic_config)


@pytest.mark.parametrize("status", ["archived", "NEW", ""])
async def test_database_rejects_an_unknown_status(database_url: str, status: str) -> None:
    statement = text(
        "INSERT INTO tasks (name, description, status) VALUES ('Name', 'Text', :status)"
    )
    engine = create_async_engine(database_url)

    try:
        async with engine.connect() as connection:
            with pytest.raises(IntegrityError, match="ck_tasks_status"):
                await connection.execute(statement, {"status": status})
    finally:
        await engine.dispose()


async def test_database_defaults_the_status_to_new(database_url: str) -> None:
    statement = text(
        "INSERT INTO tasks (name, description) VALUES ('Name', 'Text') RETURNING status"
    )
    engine = create_async_engine(database_url)

    try:
        async with engine.connect() as connection:
            status = await connection.scalar(statement)
    finally:
        await engine.dispose()

    assert status == "new"
