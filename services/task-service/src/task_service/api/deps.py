from collections.abc import AsyncIterator
from typing import Annotated

from fastapi import Depends, Request
from sqlalchemy.ext.asyncio import AsyncSession

from task_service.core.db import Database
from task_service.repositories.task import TaskRepository
from task_service.services.task import TaskService


def get_database(request: Request) -> Database:
    database: Database = request.app.state.database

    return database


DatabaseDep = Annotated[Database, Depends(get_database)]


async def get_session(database: DatabaseDep) -> AsyncIterator[AsyncSession]:
    async with database.session() as session:
        yield session


SessionDep = Annotated[AsyncSession, Depends(get_session)]


def get_task_service(session: SessionDep) -> TaskService:
    return TaskService(session, TaskRepository(session))


TaskServiceDep = Annotated[TaskService, Depends(get_task_service)]
