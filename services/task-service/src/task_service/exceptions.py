from common.errors import ConflictError, EntityNotFoundError, ServiceUnavailableError


class DatabaseUnavailableError(ServiceUnavailableError):
    def __init__(self) -> None:
        super().__init__("Database is not available")


class TaskNotFoundError(EntityNotFoundError):
    def __init__(self, task_id: int) -> None:
        super().__init__(f"Task not found: {task_id}")


class TaskLockedError(ConflictError):
    def __init__(self, task_id: int, status: str) -> None:
        super().__init__(
            f"Task {task_id} is {status}; move it to new or in_progress before editing it"
        )
