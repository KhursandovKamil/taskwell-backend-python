import logging

import pytest
from fastapi import FastAPI
from httpx import ASGITransport, AsyncClient
from pydantic import BaseModel

from common.errors import ConflictError, DomainError, EntityNotFoundError


class ChecklistItem(BaseModel):
    name: str


class Checklist(BaseModel):
    checklist_items: list[ChecklistItem]


async def test_unknown_path_returns_404_problem(client: AsyncClient) -> None:
    response = await client.get("/unknown")

    assert response.status_code == 404
    assert response.headers["content-type"] == "application/problem+json"
    assert response.json() == {
        "type": "about:blank",
        "title": "Not Found",
        "status": 404,
        "detail": "Not Found",
    }


async def test_unsupported_method_returns_405_problem(client: AsyncClient) -> None:
    response = await client.post("/health/live")

    assert response.status_code == 405
    assert response.headers["content-type"] == "application/problem+json"
    assert response.headers["allow"] == "GET"
    assert response.json()["title"] == "Method Not Allowed"


@pytest.mark.parametrize(
    ("error", "status", "title"),
    [
        (EntityNotFoundError("Nothing here"), 404, "Not Found"),
        (ConflictError("Already locked"), 409, "Conflict"),
    ],
)
async def test_domain_error_returns_its_status_and_message(
    app: FastAPI, client: AsyncClient, error: DomainError, status: int, title: str
) -> None:
    async def fail() -> None:
        raise error

    app.add_api_route("/failing", fail)

    response = await client.get("/failing")

    assert response.status_code == status
    assert response.headers["content-type"] == "application/problem+json"
    assert response.json() == {
        "type": "about:blank",
        "title": title,
        "status": status,
        "detail": str(error),
    }


async def test_invalid_input_returns_422_problem_naming_the_field(
    app: FastAPI, client: AsyncClient
) -> None:
    async def read_number(number: int) -> int:
        return number

    app.add_api_route("/numbers", read_number)

    response = await client.get("/numbers", params={"number": "abc"})
    problem = response.json()

    assert response.status_code == 422
    assert response.headers["content-type"] == "application/problem+json"
    assert (problem["type"], problem["status"]) == ("about:blank", 422)
    assert problem["title"]
    assert problem["detail"] == "Validation failed"
    assert [error["field"] for error in problem["errors"]] == ["number"]
    assert problem["errors"][0]["message"]


@pytest.mark.parametrize(
    ("body", "field"),
    [
        ('{"checklist_items": oops}', "body"),
        ("", "body"),
        ("[]", "body"),
        ("{}", "checklist_items"),
        ('{"checklist_items": [{}]}', "checklist_items.0.name"),
    ],
    ids=["malformed-json", "missing-body", "wrong-body-type", "missing-field", "nested-field"],
)
async def test_invalid_body_returns_422_problem_naming_the_field(
    app: FastAPI, client: AsyncClient, body: str, field: str
) -> None:
    async def create_checklist(checklist: Checklist) -> None:
        pass

    app.add_api_route("/checklists", create_checklist, methods=["POST"])

    response = await client.post(
        "/checklists", content=body, headers={"content-type": "application/json"}
    )

    assert response.status_code == 422
    assert [error["field"] for error in response.json()["errors"]] == [field]


async def test_unexpected_failure_hides_details_from_the_client_and_logs_the_request(
    app: FastAPI, client: AsyncClient, caplog: pytest.LogCaptureFixture
) -> None:
    async def fail() -> None:
        raise RuntimeError("secret detail")

    app.add_api_route("/failing", fail)

    response = await client.get("/failing")
    error_records = [record for record in caplog.records if record.levelno == logging.ERROR]

    assert response.status_code == 500
    assert response.headers["content-type"] == "application/problem+json"
    assert response.json() == {
        "type": "about:blank",
        "title": "Internal Server Error",
        "status": 500,
        "detail": "Unexpected error",
    }
    assert [record.getMessage() for record in error_records] == ["Unhandled error on GET /failing"]
    assert error_records[0].exc_info is None


async def test_unexpected_failure_is_reraised_to_the_server(app: FastAPI) -> None:
    async def fail() -> None:
        raise RuntimeError("secret detail")

    app.add_api_route("/failing", fail)

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        with pytest.raises(RuntimeError, match="secret detail"):
            await client.get("/failing")
