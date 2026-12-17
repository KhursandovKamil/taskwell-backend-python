from sqlalchemy import ForeignKey, false
from sqlalchemy.orm import Mapped, mapped_column

from common.models import BaseEntity


class ChecklistItem(BaseEntity):
    __tablename__ = "checklist_items"

    task_id: Mapped[int] = mapped_column(ForeignKey("tasks.id"), index=True)
    is_checked: Mapped[bool] = mapped_column(server_default=false())
