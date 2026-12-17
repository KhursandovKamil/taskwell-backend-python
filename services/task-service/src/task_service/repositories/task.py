from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from task_service.models import Task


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
