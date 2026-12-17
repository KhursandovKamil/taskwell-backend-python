import logging
from collections.abc import Sequence

from sqlalchemy.ext.asyncio import AsyncSession

from common.pagination import Page
from task_service.exceptions import TaskNotFoundError
from task_service.models import ChecklistItem, Task, TaskStatus
from task_service.repositories.task import TaskRepository
from task_service.schemas.task import (
    ChangeTaskStatusRequest,
    CreateTaskRequest,
    TaskResponse,
    TaskSummaryResponse,
)

log = logging.getLogger(__name__)


class TaskService:
    def __init__(self, session: AsyncSession, repository: TaskRepository) -> None:
        self._session = session
        self._repository = repository

    async def create(self, request: CreateTaskRequest) -> TaskResponse:
        status = TaskStatus(request.status)
        is_done = status is TaskStatus.DONE
        task = Task(
            name=request.name,
            description=request.description,
            status=status,
            checklist_items=[
                ChecklistItem(name=item.name, is_checked=is_done or item.is_checked)
                for item in request.checklist_items
            ],
        )

        async with self._session.begin():
            response = TaskResponse.model_validate(await self._repository.add(task))

        log.info("Created task %s", response.id)

        return response

    async def find_by_id(self, task_id: int) -> TaskResponse:
        log.debug("Finding task %s", task_id)

        async with self._session.begin():
            return TaskResponse.model_validate(await self._get_entity(task_id))

    async def find_page(
        self, status: TaskStatus | None, page: int, size: int
    ) -> Page[TaskSummaryResponse]:
        log.debug("Finding tasks: status=%s page=%s size=%s", status, page, size)

        offset = page * size

        async with self._session.begin():
            total = await self._repository.count(status)
            tasks: Sequence[Task] = []

            if offset < total:
                tasks = await self._repository.list_page(status, offset=offset, limit=size)

            items = [TaskSummaryResponse.model_validate(task) for task in tasks]

        return Page(items=items, total=total, page=page, size=size)

    async def change_status(self, task_id: int, request: ChangeTaskStatusRequest) -> TaskResponse:
        async with self._session.begin():
            task = await self._get_entity(task_id, for_update=True)

            self._set_status(task, request.status)
            await self._session.flush()
            response = TaskResponse.model_validate(task)

        log.info("Changed status of task %s to %s", task_id, response.status)

        return response

    async def delete(self, task_id: int) -> None:
        async with self._session.begin():
            task = await self._get_entity(task_id, for_update=True)

            if task.status is TaskStatus.DELETED:
                return

            self._set_status(task, TaskStatus.DELETED)

        log.info("Deleted task %s", task_id)

    def _set_status(self, task: Task, status: TaskStatus) -> None:
        task.status = status
        task.mark_updated()

        if status is TaskStatus.DONE:
            for item in task.checklist_items:
                item.is_checked = True

    async def _get_entity(self, task_id: int, *, for_update: bool = False) -> Task:
        task = await self._repository.get(task_id, for_update=for_update)

        if task is None:
            raise TaskNotFoundError(task_id)

        return task
