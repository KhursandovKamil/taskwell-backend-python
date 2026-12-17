"""index tasks by status and inserted on"""

from collections.abc import Sequence

from alembic import op

revision: str = "06ded84156fb"
down_revision: str | Sequence[str] | None = "11063aef82b8"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_index(
        "ix_tasks_status_inserted_on_id", "tasks", ["status", "inserted_on", "id"], unique=False
    )


def downgrade() -> None:
    op.drop_index("ix_tasks_status_inserted_on_id", table_name="tasks")
