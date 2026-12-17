from collections.abc import AsyncIterator, Iterator
from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from asgi_lifespan import LifespanManager
from fastapi import FastAPI
from httpx import ASGITransport, AsyncClient
from pydantic import PostgresDsn
from pydantic_settings import SettingsConfigDict
from testcontainers.community.postgres import PostgresContainer

from task_service.config import Settings
from task_service.main import create_app

SERVICE_ROOT = Path(__file__).parents[1]


class SettingsWithoutEnvFile(Settings):
    model_config = SettingsConfigDict(env_file=None)


@pytest.fixture(scope="session")
def alembic_config() -> Config:
    return Config(SERVICE_ROOT / "alembic.ini")


@pytest.fixture(scope="session")
def postgres_container() -> Iterator[PostgresContainer]:
    with PostgresContainer("postgres:18-alpine", driver="asyncpg") as postgres:
        yield postgres


@pytest.fixture(scope="session")
def database_url(postgres_container: PostgresContainer, alembic_config: Config) -> str:
    url = postgres_container.get_connection_url()

    alembic_config.set_main_option("sqlalchemy.url", url)
    command.upgrade(alembic_config, "head")

    return url


@pytest.fixture
def app(database_url: str) -> FastAPI:
    return create_app(SettingsWithoutEnvFile(database_url=PostgresDsn(database_url)))


@pytest.fixture
async def client(app: FastAPI) -> AsyncIterator[AsyncClient]:
    async with LifespanManager(app) as manager:
        transport = ASGITransport(app=manager.app, raise_app_exceptions=False)

        async with AsyncClient(transport=transport, base_url="http://test") as client:
            yield client
