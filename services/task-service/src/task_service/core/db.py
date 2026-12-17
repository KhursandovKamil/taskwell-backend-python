import asyncio
import logging

from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from task_service.exceptions import DatabaseUnavailableError

PING_TIMEOUT_SECONDS = 2

log = logging.getLogger(__name__)


class Database:
    def __init__(self, url: str, *, pool_size: int, echo: bool) -> None:
        self._engine = create_async_engine(url, pool_size=pool_size, echo=echo, pool_pre_ping=True)
        self._session_factory = async_sessionmaker(self._engine, expire_on_commit=False)

    def session(self) -> AsyncSession:
        return self._session_factory()

    async def ping(self) -> None:
        try:
            async with asyncio.timeout(PING_TIMEOUT_SECONDS), self._engine.connect() as connection:
                await connection.execute(text("SELECT 1"))
        except (OSError, SQLAlchemyError) as error:
            log.warning("Database did not answer: %r", error)

            raise DatabaseUnavailableError from error

    async def dispose(self) -> None:
        await self._engine.dispose()
