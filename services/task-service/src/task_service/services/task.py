import logging
from collections.abc import Collection, Sequence

from sqlalchemy.ext.asyncio import AsyncSession

from common.errors import InvalidInputError
from common.pagination import Page
from task_service.exceptions import TaskLockedError, TaskNotFoundError
from task_service.models import ChecklistItem, Task, TaskStatus
from task_service.repositories.task import TaskRepository
from task_service.schemas.task import (
    ChangeTaskStatusRequest,
    CreateTaskRequest,
    TaskResponse,
    TaskSummaryResponse,
    UpdateChecklistItemRequest,
    UpdateTaskRequest,
)

log = logging.getLogger(__name__)


def _check_item_ids(
    requested_items: Sequence[UpdateChecklistItemRequest], existing_ids: Collection[int]
) -> None:
    messages_by_field: dict[str, str] = {}
    seen_ids: set[int] = set()

    for index, item in enumerate(requested_items):
        if item.id is None:
            continue

        field = f"checklist_items.{index}.id"

        if item.id not in existing_ids:
            messages_by_field[field] = "Checklist item does not belong to this task"
        elif item.id in seen_ids:
            messages_by_field[field] = "Checklist item appears more than once"

        seen_ids.add(item.id)

    if messages_by_field:
        raise InvalidInputError(messages_by_field)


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

    async def update(self, task_id: int, request: UpdateTaskRequest) -> TaskResponse:
        async with self._session.begin():
            task = await self._get_entity(task_id, for_update=True)

            if task.is_locked:
                raise TaskLockedError(task_id, task.status)

            task.name = request.name
            task.description = request.description

            if "checklist_items" in request.model_fields_set:
                self._replace_checklist(task, request.checklist_items)

            self._set_status(task, request.status)
            await self._session.flush()
            response = TaskResponse.model_validate(task)

        log.info("Updated task %s", task_id)

        return response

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

    def _replace_checklist(
        self, task: Task, requested_items: Sequence[UpdateChecklistItemRequest]
    ) -> None:
        existing_items = {item.id: item for item in task.checklist_items}
        kept_ids = {item.id for item in requested_items}
        added_items: list[ChecklistItem] = []

        _check_item_ids(requested_items, existing_items.keys())

        for requested in requested_items:
            if requested.id is None:
                added_items.append(
                    ChecklistItem(name=requested.name, is_checked=requested.is_checked)
                )
                continue

            item = existing_items[requested.id]

            item.name = requested.name

            if "is_checked" in requested.model_fields_set:
                item.is_checked = requested.is_checked

        kept_items = [item for item in task.checklist_items if item.id in kept_ids]

        task.checklist_items = [*kept_items, *added_items]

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
