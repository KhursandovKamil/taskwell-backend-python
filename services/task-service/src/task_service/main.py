from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager

from fastapi import FastAPI

from common.errors import register_exception_handlers
from task_service.api import health, tasks
from task_service.config import Settings, get_settings
from task_service.core.db import Database
from task_service.core.logging import configure_logging


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None]:
    settings: Settings = app.state.settings
    database = Database(
        str(settings.database_url),
        pool_size=settings.database_pool_size,
        echo=settings.database_echo,
    )

    app.state.database = database

    try:
        yield
    finally:
        await database.dispose()


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or get_settings()

    configure_logging(settings.log_level)

    app = FastAPI(title="task-service", lifespan=lifespan)

    app.state.settings = settings
    register_exception_handlers(app)
    app.include_router(health.router)
    app.include_router(tasks.router)

    return app
