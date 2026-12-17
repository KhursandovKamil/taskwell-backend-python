from common.errors import ServiceUnavailableError


class DatabaseUnavailableError(ServiceUnavailableError):
    def __init__(self) -> None:
        super().__init__("Database is not available")
