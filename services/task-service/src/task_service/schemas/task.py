from enum import StrEnum
from typing import Annotated

from pydantic import AfterValidator, Field, StringConstraints

from common.models import NAME_MAX_LENGTH
from common.schemas import EntitySchema, Schema
from task_service.models import TaskStatus
from task_service.models.task import DESCRIPTION_MAX_LENGTH

CHECKLIST_MAX_ITEMS = 20


def reject_null_characters(text: str) -> str:
    if "\0" in text:
        raise ValueError("Text must not contain null characters")

    return text


Name = Annotated[
    str,
    StringConstraints(strip_whitespace=True, min_length=1, max_length=NAME_MAX_LENGTH),
    AfterValidator(reject_null_characters),
]
Description = Annotated[
    str,
    StringConstraints(strip_whitespace=True, min_length=1, max_length=DESCRIPTION_MAX_LENGTH),
    AfterValidator(reject_null_characters),
]


class InitialStatus(StrEnum):
    NEW = TaskStatus.NEW.value
    IN_PROGRESS = TaskStatus.IN_PROGRESS.value
    DONE = TaskStatus.DONE.value


class CreateChecklistItemRequest(Schema):
    name: Name
    is_checked: bool = False


class CreateTaskRequest(Schema):
    name: Name
    description: Description
    status: InitialStatus = InitialStatus.NEW
    checklist_items: list[CreateChecklistItemRequest] = Field(
        default=[], max_length=CHECKLIST_MAX_ITEMS
    )


class ChangeTaskStatusRequest(Schema):
    status: TaskStatus


class ChecklistItemResponse(EntitySchema):
    is_checked: bool


class TaskSummaryResponse(EntitySchema):
    description: str
    status: TaskStatus


class TaskResponse(TaskSummaryResponse):
    checklist_items: list[ChecklistItemResponse]
