import logging
from http import HTTPStatus
from typing import Annotated, Any

from fastapi import APIRouter, Path, Query

from common.errors import PROBLEM_OPENAPI_CONTENT, VALIDATION_PROBLEM_OPENAPI_CONTENT
from common.pagination import MAX_PAGE_SIZE, Page
from task_service.api.deps import TaskServiceDep
from task_service.models import TaskStatus
from task_service.schemas.task import (
    ChangeTaskStatusRequest,
    CreateTaskRequest,
    TaskResponse,
    TaskSummaryResponse,
    UpdateTaskRequest,
)

MAX_TASK_ID = 2**63 - 1
INVALID_INPUT_RESPONSE: dict[int | str, dict[str, Any]] = {
    HTTPStatus.UNPROCESSABLE_ENTITY: {
        "description": "Invalid input",
        "content": VALIDATION_PROBLEM_OPENAPI_CONTENT,
    }
}
TASK_NOT_FOUND_RESPONSE: dict[int | str, dict[str, Any]] = {
    HTTPStatus.NOT_FOUND: {
        "description": "Task not found",
        "content": PROBLEM_OPENAPI_CONTENT,
    }
}
TASK_LOCKED_RESPONSE: dict[int | str, dict[str, Any]] = {
    HTTPStatus.CONFLICT: {
        "description": "Task is done or deleted",
        "content": PROBLEM_OPENAPI_CONTENT,
    }
}

log = logging.getLogger(__name__)

router = APIRouter(prefix="/tasks", tags=["tasks"], responses=INVALID_INPUT_RESPONSE)

TaskId = Annotated[int, Path(gt=0, le=MAX_TASK_ID)]
PageNumber = Annotated[int, Query(ge=0)]
PageSize = Annotated[int, Query(gt=0, le=MAX_PAGE_SIZE)]


@router.post("", status_code=HTTPStatus.CREATED)
async def create_task(request: CreateTaskRequest, service: TaskServiceDep) -> TaskResponse:
    log.info("Creating task")

    return await service.create(request)


@router.get("")
async def list_tasks(
    service: TaskServiceDep,
    status: TaskStatus | None = None,
    page: PageNumber = 0,
    size: PageSize = MAX_PAGE_SIZE,
) -> Page[TaskSummaryResponse]:
    log.debug("Listing tasks: status=%s page=%s size=%s", status, page, size)

    return await service.find_page(status, page, size)


@router.get("/{task_id}", responses=TASK_NOT_FOUND_RESPONSE)
async def get_task(task_id: TaskId, service: TaskServiceDep) -> TaskResponse:
    log.debug("Fetching task %s", task_id)

    return await service.find_by_id(task_id)


@router.put("/{task_id}", responses={**TASK_NOT_FOUND_RESPONSE, **TASK_LOCKED_RESPONSE})
async def update_task(
    task_id: TaskId, request: UpdateTaskRequest, service: TaskServiceDep
) -> TaskResponse:
    log.info("Updating task %s", task_id)

    return await service.update(task_id, request)


@router.patch("/{task_id}/status", responses=TASK_NOT_FOUND_RESPONSE)
async def change_task_status(
    task_id: TaskId, request: ChangeTaskStatusRequest, service: TaskServiceDep
) -> TaskResponse:
    log.info("Changing status of task %s", task_id)

    return await service.change_status(task_id, request)


@router.delete("/{task_id}", status_code=HTTPStatus.NO_CONTENT, responses=TASK_NOT_FOUND_RESPONSE)
async def delete_task(task_id: TaskId, service: TaskServiceDep) -> None:
    log.info("Deleting task %s", task_id)

    await service.delete(task_id)
