from collections.abc import Sequence

from sqlalchemy import ColumnElement, func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from task_service.models import Task, TaskStatus


def _matches_status(status: TaskStatus | None) -> ColumnElement[bool]:
    if status is None:
        return Task.status != TaskStatus.DELETED

    return Task.status == status


class TaskRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def add(self, task: Task) -> Task:
        self._session.add(task)
        await self._session.flush()

        return task

    async def get(self, task_id: int, *, for_update: bool = False) -> Task | None:
        return await self._session.get(
            Task,
            task_id,
            options=[selectinload(Task.checklist_items)],
            with_for_update=for_update,
            populate_existing=for_update,
        )

    async def list_page(
        self, status: TaskStatus | None, *, offset: int, limit: int
    ) -> Sequence[Task]:
        statement = (
            select(Task)
            .where(_matches_status(status))
            .order_by(Task.inserted_on.desc(), Task.id.desc())
            .offset(offset)
            .limit(limit)
        )

        return (await self._session.scalars(statement)).all()

    async def count(self, status: TaskStatus | None) -> int:
        statement = select(func.count()).select_from(Task).where(_matches_status(status))

        return (await self._session.scalars(statement)).one()
