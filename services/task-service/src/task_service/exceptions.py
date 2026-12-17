from common.errors import EntityNotFoundError, ServiceUnavailableError


class DatabaseUnavailableError(ServiceUnavailableError):
    def __init__(self) -> None:
        super().__init__("Database is not available")


class TaskNotFoundError(EntityNotFoundError):
    def __init__(self, task_id: int) -> None:
        super().__init__(f"Task not found: {task_id}")
