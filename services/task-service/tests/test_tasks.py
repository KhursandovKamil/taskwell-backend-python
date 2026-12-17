from collections.abc import AsyncIterator, Iterator
from datetime import UTC, datetime, timedelta
from typing import Any

import pytest
from httpx import AsyncClient, Response
from sqlalchemy import Engine, event, text
from sqlalchemy.ext.asyncio import create_async_engine

UNSAVEABLE_ITEM_NAME = "This item cannot be saved"
UNKNOWN_TASK_ID = 2**63 - 1


def task_body(**overrides: object) -> dict[str, object]:
    return {"name": "Plan the trip", "description": "Book everything for May", **overrides}


def item_bodies(count: int) -> list[dict[str, object]]:
    return [{"name": f"Step {number}"} for number in range(count)]


async def create_task(client: AsyncClient, **overrides: object) -> dict[str, Any]:
    response = await client.post("/tasks", json=task_body(**overrides))

    assert response.status_code == 201

    return response.json()


def assert_problem(response: Response, status: int) -> None:
    assert response.status_code == status
    assert response.headers["content-type"] == "application/problem+json"
    assert {"type", "title", "status", "detail"} <= response.json().keys()
    assert response.json()["status"] == status


def assert_invalid_fields(response: Response, *fields: str) -> None:
    assert_problem(response, 422)

    errors = response.json()["errors"]

    assert sorted(error["field"] for error in errors) == sorted(fields)
    assert all(error["message"] for error in errors)


@pytest.fixture
async def unsaveable_item(database_url: str) -> AsyncIterator[dict[str, object]]:
    engine = create_async_engine(database_url)

    async with engine.begin() as connection:
        await connection.execute(
            text(
                "ALTER TABLE checklist_items ADD CONSTRAINT reject_item "
                f"CHECK (name <> '{UNSAVEABLE_ITEM_NAME}')"
            )
        )

    yield {"name": UNSAVEABLE_ITEM_NAME}

    async with engine.begin() as connection:
        await connection.execute(text("ALTER TABLE checklist_items DROP CONSTRAINT reject_item"))

    await engine.dispose()


@pytest.fixture
def executed_queries() -> Iterator[list[str]]:
    queries: list[str] = []

    def record_query(*args: Any) -> None:
        queries.append(args[2])

    event.listen(Engine, "before_cursor_execute", record_query)

    yield queries

    event.remove(Engine, "before_cursor_execute", record_query)


async def test_create_returns_the_full_task(client: AsyncClient) -> None:
    body = task_body(
        status="in_progress",
        checklist_items=[{"name": "Buy tickets", "is_checked": True}, {"name": "Pack"}],
    )

    response = await client.post("/tasks", json=body)
    task = response.json()
    first_item, second_item = task["checklist_items"]

    assert response.status_code == 201
    assert task == {
        "id": task["id"],
        "name": "Plan the trip",
        "description": "Book everything for May",
        "status": "in_progress",
        "inserted_on": task["inserted_on"],
        "updated_on": task["updated_on"],
        "checklist_items": [
            {
                "id": first_item["id"],
                "name": "Buy tickets",
                "is_checked": True,
                "inserted_on": first_item["inserted_on"],
                "updated_on": first_item["updated_on"],
            },
            {
                "id": second_item["id"],
                "name": "Pack",
                "is_checked": False,
                "inserted_on": second_item["inserted_on"],
                "updated_on": second_item["updated_on"],
            },
        ],
    }
    assert isinstance(task["id"], int)
    assert isinstance(first_item["id"], int)


async def test_create_sets_timezone_aware_timestamps_and_ignores_sent_ones(
    client: AsyncClient,
) -> None:
    sent = "2001-01-01T00:00:00Z"

    task = await create_task(
        client,
        inserted_on=sent,
        updated_on=sent,
        checklist_items=[{"name": "Pack", "inserted_on": sent, "updated_on": sent}],
    )

    for entity in (task, *task["checklist_items"]):
        for field in ("inserted_on", "updated_on"):
            timestamp = datetime.fromisoformat(entity[field])

            assert abs(datetime.now(UTC) - timestamp) < timedelta(minutes=1)


@pytest.mark.parametrize("overrides", [{}, {"checklist_items": []}], ids=["left-out", "empty"])
async def test_create_without_checklist_items(
    client: AsyncClient, overrides: dict[str, object]
) -> None:
    task = await create_task(client, **overrides)

    assert task["checklist_items"] == []


async def test_create_defaults_status_to_new(client: AsyncClient) -> None:
    task = await create_task(client)

    assert task["status"] == "new"


@pytest.mark.parametrize("status", ["new", "in_progress", "done"])
async def test_create_accepts_initial_status(client: AsyncClient, status: str) -> None:
    task = await create_task(client, status=status)

    assert task["status"] == status


@pytest.mark.parametrize("status", ["deleted", "archived", "NEW", "", None])
async def test_create_rejects_other_status(client: AsyncClient, status: str | None) -> None:
    response = await client.post("/tasks", json=task_body(status=status))

    assert_invalid_fields(response, "status")
    assert response.json()["errors"][0]["message"] == (
        "Input should be 'new', 'in_progress' or 'done'"
    )


async def test_create_as_done_checks_every_item(client: AsyncClient) -> None:
    items = [{"name": "Left out"}, {"name": "Sent", "is_checked": False}]

    created = await create_task(client, status="done", checklist_items=items)
    stored = (await client.get(f"/tasks/{created['id']}")).json()

    assert [item["is_checked"] for item in created["checklist_items"]] == [True, True]
    assert stored == created


async def test_create_with_every_item_checked_keeps_the_status(client: AsyncClient) -> None:
    task = await create_task(client, checklist_items=[{"name": "Pack", "is_checked": True}])

    assert task["status"] == "new"


async def test_create_saves_nothing_when_an_item_cannot_be_saved(
    client: AsyncClient, unsaveable_item: dict[str, object]
) -> None:
    previous_task = await create_task(client)

    response = await client.post(
        "/tasks", json=task_body(checklist_items=[{"name": "Pack"}, unsaveable_item])
    )
    next_task = await create_task(client)
    failed_task_id = previous_task["id"] + 1

    assert_problem(response, 500)
    assert next_task["id"] == failed_task_id + 1
    assert_problem(await client.get(f"/tasks/{failed_task_id}"), 404)


async def test_create_trims_text(client: AsyncClient) -> None:
    task = await create_task(
        client,
        name="  Plan the trip\t",
        description="\n Book  everything ",
        checklist_items=[{"name": "  Pack "}],
    )

    assert task["name"] == "Plan the trip"
    assert task["description"] == "Book  everything"
    assert task["checklist_items"][0]["name"] == "Pack"


async def test_create_rejects_missing_fields(client: AsyncClient) -> None:
    unnamed_item: dict[str, object] = {}

    response = await client.post("/tasks", json={"checklist_items": [unnamed_item]})

    assert_invalid_fields(response, "name", "description", "checklist_items.0.name")


@pytest.mark.parametrize("value", ["", " \t\n ", None, 5, "null\0character"])
async def test_create_rejects_invalid_text(client: AsyncClient, value: object) -> None:
    response = await client.post(
        "/tasks",
        json={"name": value, "description": value, "checklist_items": [{"name": value}]},
    )

    assert_invalid_fields(response, "name", "description", "checklist_items.0.name")


async def test_create_accepts_text_at_the_length_limits_after_trimming(
    client: AsyncClient,
) -> None:
    name = "é" * 255
    description = "é" * 1000

    task = await create_task(
        client,
        name=f"  {name}  ",
        description=f"  {description}  ",
        checklist_items=[{"name": f"  {name}  "}],
    )

    assert task["name"] == name
    assert task["description"] == description
    assert task["checklist_items"][0]["name"] == name


async def test_create_rejects_text_over_the_length_limits(client: AsyncClient) -> None:
    response = await client.post(
        "/tasks",
        json={
            "name": "a" * 256,
            "description": "a" * 1001,
            "checklist_items": [{"name": "a" * 256}],
        },
    )

    assert_invalid_fields(response, "name", "description", "checklist_items.0.name")


async def test_create_accepts_20_checklist_items(client: AsyncClient) -> None:
    items = item_bodies(20)

    task = await create_task(client, checklist_items=items)

    assert [item["name"] for item in task["checklist_items"]] == [item["name"] for item in items]


async def test_create_rejects_21_checklist_items(client: AsyncClient) -> None:
    response = await client.post("/tasks", json=task_body(checklist_items=item_bodies(21)))

    assert_invalid_fields(response, "checklist_items")


async def test_create_rejects_null_checklist_items(client: AsyncClient) -> None:
    response = await client.post("/tasks", json=task_body(checklist_items=None))

    assert_invalid_fields(response, "checklist_items")


async def test_create_rejects_invalid_is_checked(client: AsyncClient) -> None:
    items = [{"name": "Pack"}, {"name": "Leave", "is_checked": None}]

    response = await client.post("/tasks", json=task_body(checklist_items=items))

    assert_invalid_fields(response, "checklist_items.1.is_checked")


async def test_get_returns_the_created_task_with_items_ordered_by_id(client: AsyncClient) -> None:
    created = await create_task(client, checklist_items=item_bodies(20))

    response = await client.get(f"/tasks/{created['id']}")
    item_ids = [item["id"] for item in response.json()["checklist_items"]]

    assert response.status_code == 200
    assert response.json() == created
    assert item_ids == sorted(item_ids)


async def test_get_returns_only_the_items_of_the_task(client: AsyncClient) -> None:
    task = await create_task(client, checklist_items=[{"name": "Pack"}])
    await create_task(client, checklist_items=[{"name": "Belongs to another task"}])

    response = await client.get(f"/tasks/{task['id']}")

    assert [item["name"] for item in response.json()["checklist_items"]] == ["Pack"]


async def test_get_runs_the_same_number_of_queries_for_any_number_of_items(
    client: AsyncClient, executed_queries: list[str]
) -> None:
    small_task = await create_task(client, checklist_items=item_bodies(1))
    large_task = await create_task(client, checklist_items=item_bodies(20))

    executed_queries.clear()
    await client.get(f"/tasks/{small_task['id']}")
    small_task_query_count = len(executed_queries)

    executed_queries.clear()
    await client.get(f"/tasks/{large_task['id']}")

    assert len(executed_queries) == small_task_query_count > 0


async def test_get_returns_404_problem_for_an_unknown_task(client: AsyncClient) -> None:
    response = await client.get(f"/tasks/{UNKNOWN_TASK_ID}")

    assert_problem(response, 404)
    assert response.json()["detail"] == f"Task not found: {UNKNOWN_TASK_ID}"


@pytest.mark.parametrize("task_id", ["abc", "0", "-1", str(2**63)])
async def test_get_rejects_an_invalid_id(client: AsyncClient, task_id: str) -> None:
    response = await client.get(f"/tasks/{task_id}")

    assert_invalid_fields(response, "task_id")


async def test_openapi_describes_the_task_problem_responses(client: AsyncClient) -> None:
    paths = (await client.get("/openapi.json")).json()["paths"]
    create_responses = paths["/tasks"]["post"]["responses"]
    get_responses = paths["/tasks/{task_id}"]["get"]["responses"]

    for problem in (create_responses["422"], get_responses["404"], get_responses["422"]):
        assert list(problem["content"]) == ["application/problem+json"]


async def test_openapi_describes_the_errors_list_of_validation_problems(
    client: AsyncClient,
) -> None:
    paths = (await client.get("/openapi.json")).json()["paths"]
    create_responses = paths["/tasks"]["post"]["responses"]
    get_responses = paths["/tasks/{task_id}"]["get"]["responses"]
    not_found_schema = get_responses["404"]["content"]["application/problem+json"]["schema"]

    for problem in (create_responses["422"], get_responses["422"]):
        schema = problem["content"]["application/problem+json"]["schema"]

        assert schema["required"] == ["type", "title", "status", "detail", "errors"]
        assert schema["properties"].keys() == set(schema["required"])
        assert schema["properties"]["errors"] == {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {"field": {"type": "string"}, "message": {"type": "string"}},
                "required": ["field", "message"],
            },
        }

    assert not_found_schema["required"] == ["type", "title", "status", "detail"]
    assert "errors" not in not_found_schema["properties"]
