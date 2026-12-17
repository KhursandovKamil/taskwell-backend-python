from enum import StrEnum

from sqlalchemy import Enum, Index, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from common.models import BaseEntity
from task_service.models.checklist_item import ChecklistItem

DESCRIPTION_MAX_LENGTH = 1000
STATUS_MAX_LENGTH = 20


class TaskStatus(StrEnum):
    NEW = "new"
    IN_PROGRESS = "in_progress"
    DONE = "done"
    DELETED = "deleted"


LOCKED_STATUSES = frozenset({TaskStatus.DONE, TaskStatus.DELETED})


def enum_values(enum: type[StrEnum]) -> list[str]:
    return [member.value for member in enum]


class Task(BaseEntity):
    __tablename__ = "tasks"
    __table_args__ = (Index("ix_tasks_status_inserted_on_id", "status", "inserted_on", "id"),)

    description: Mapped[str] = mapped_column(String(DESCRIPTION_MAX_LENGTH))
    status: Mapped[TaskStatus] = mapped_column(
        Enum(
            TaskStatus,
            name="status",
            native_enum=False,
            create_constraint=True,
            length=STATUS_MAX_LENGTH,
            values_callable=enum_values,
        ),
        server_default=TaskStatus.NEW.value,
    )
    checklist_items: Mapped[list[ChecklistItem]] = relationship(
        order_by=ChecklistItem.id, lazy="raise", cascade="all, delete-orphan"
    )

    @property
    def is_locked(self) -> bool:
        return self.status in LOCKED_STATUSES
