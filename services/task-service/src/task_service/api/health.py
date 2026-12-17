from http import HTTPStatus

from fastapi import APIRouter

from common.errors import PROBLEM_OPENAPI_CONTENT
from task_service.api.deps import DatabaseDep

router = APIRouter(prefix="/health", tags=["health"])


@router.get("/live")
async def live() -> dict[str, str]:
    return {"status": "up"}


@router.get(
    "/ready",
    responses={
        HTTPStatus.SERVICE_UNAVAILABLE: {
            "description": "Database is not available",
            "content": PROBLEM_OPENAPI_CONTENT,
        }
    },
)
async def ready(database: DatabaseDep) -> dict[str, str]:
    await database.ping()

    return {"status": "up"}
