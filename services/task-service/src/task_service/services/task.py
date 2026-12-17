import logging

from sqlalchemy.ext.asyncio import AsyncSession

from task_service.exceptions import TaskNotFoundError
from task_service.models import ChecklistItem, Task, TaskStatus
from task_service.repositories.task import TaskRepository
from task_service.schemas.task import CreateTaskRequest, TaskResponse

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

    async def _get_entity(self, task_id: int) -> Task:
        task = await self._repository.get(task_id)

        if task is None:
            raise TaskNotFoundError(task_id)

        return task
