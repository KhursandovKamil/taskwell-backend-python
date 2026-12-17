import asyncio
from collections.abc import AsyncIterator, Iterator
from datetime import UTC, datetime, timedelta
from typing import Any

import pytest
from httpx import AsyncClient, Response
from sqlalchemy import Engine, event, text
from sqlalchemy.ext.asyncio import AsyncConnection, create_async_engine

UNSAVEABLE_ITEM_NAME = "This item cannot be saved"
UNKNOWN_TASK_ID = 2**63 - 1
UNKNOWN_ITEM_ID = 2**63 - 1
STATUSES = ["new", "in_progress", "done", "deleted"]
LOCK_WAIT_TIMEOUT_SECONDS = 10
MAX_PAGE_SIZE = 200


def task_body(**overrides: object) -> dict[str, object]:
    return {"name": "Plan the trip", "description": "Book everything for May", **overrides}


def item_bodies(count: int) -> list[dict[str, object]]:
    return [{"name": f"Step {number}"} for number in range(count)]


async def create_task(client: AsyncClient, **overrides: object) -> dict[str, Any]:
    response = await client.post("/tasks", json=task_body(**overrides))

    assert response.status_code == 201

    return response.json()


async def get_task(client: AsyncClient, task_id: int) -> dict[str, Any]:
    response = await client.get(f"/tasks/{task_id}")

    assert response.status_code == 200

    return response.json()


async def change_status(client: AsyncClient, task_id: int, status: str) -> dict[str, Any]:
    response = await client.patch(f"/tasks/{task_id}/status", json={"status": status})

    assert response.status_code == 200

    return response.json()


async def put_task(client: AsyncClient, task_id: int, **overrides: object) -> Response:
    return await client.put(f"/tasks/{task_id}", json=task_body(**{"status": "new", **overrides}))


async def edit_task(client: AsyncClient, task_id: int, **overrides: object) -> dict[str, Any]:
    response = await put_task(client, task_id, **overrides)

    assert response.status_code == 200

    return response.json()


async def delete_task(client: AsyncClient, task_id: int) -> None:
    response = await client.delete(f"/tasks/{task_id}")

    assert response.status_code == 204
    assert response.content == b""


async def list_tasks(client: AsyncClient, **params: str | int) -> dict[str, Any]:
    response = await client.get("/tasks", params=params)

    assert response.status_code == 200

    return response.json()


def task_ids(page: dict[str, Any]) -> list[int]:
    return [task["id"] for task in page["items"]]


def updated_on(entity: dict[str, Any]) -> datetime:
    return datetime.fromisoformat(entity["updated_on"])


async def hold_task(connection: AsyncConnection, task_id: int) -> None:
    await connection.execute(
        text("SELECT id FROM tasks WHERE id = :task_id FOR UPDATE"), {"task_id": task_id}
    )


async def wait_for_blocked_writes(connection: AsyncConnection, count: int) -> None:
    blocked_writes = text("SELECT count(*) FROM pg_locks WHERE NOT granted")

    async with asyncio.timeout(LOCK_WAIT_TIMEOUT_SECONDS):
        while await connection.scalar(blocked_writes) != count:
            await connection.execute(text("SELECT pg_sleep(0.01)"))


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
async def competing_connection(database_url: str) -> AsyncIterator[AsyncConnection]:
    engine = create_async_engine(database_url)

    async with engine.connect() as connection:
        yield connection

    await engine.dispose()


@pytest.fixture
async def no_other_tasks(competing_connection: AsyncConnection) -> None:
    await competing_connection.execute(text("TRUNCATE checklist_items, tasks"))
    await competing_connection.commit()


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


@pytest.mark.parametrize("target", STATUSES)
@pytest.mark.parametrize("source", STATUSES)
async def test_patch_moves_a_task_from_any_status_to_any_status(
    client: AsyncClient, source: str, target: str
) -> None:
    items = [{"name": "Buy tickets", "is_checked": True}, {"name": "Pack"}]
    created = await create_task(client, checklist_items=items)
    moved = await change_status(client, created["id"], source)

    response = await client.patch(f"/tasks/{created['id']}/status", json={"status": target})
    task = response.json()
    is_every_item_checked = "done" in (source, target)

    assert response.status_code == 200
    assert task == {
        **moved,
        "status": target,
        "updated_on": task["updated_on"],
        "checklist_items": task["checklist_items"],
    }
    assert [item["is_checked"] for item in task["checklist_items"]] == [True, is_every_item_checked]
    assert updated_on(task) > updated_on(moved) > updated_on(created)
    assert await get_task(client, created["id"]) == task


async def test_patch_to_done_updates_only_the_items_it_checks(client: AsyncClient) -> None:
    items = [{"name": "Buy tickets", "is_checked": True}, {"name": "Pack"}, {"name": "Leave"}]
    created = await create_task(client, checklist_items=items)
    checked_item, *unchecked_items = created["checklist_items"]

    task = await change_status(client, created["id"], "done")
    kept_item, *changed_items = task["checklist_items"]

    assert kept_item == checked_item

    for before, after in zip(unchecked_items, changed_items, strict=True):
        assert after == {**before, "is_checked": True, "updated_on": after["updated_on"]}
        assert updated_on(after) > updated_on(before)


@pytest.mark.parametrize("status", ["new", "in_progress", "deleted"])
async def test_patch_to_another_status_leaves_the_items_as_they_are(
    client: AsyncClient, status: str
) -> None:
    items = [{"name": "Buy tickets", "is_checked": True}, {"name": "Pack"}]
    created = await create_task(client, checklist_items=items)

    task = await change_status(client, created["id"], status)

    assert task["checklist_items"] == created["checklist_items"]


async def test_reopened_done_task_keeps_its_items_checked(client: AsyncClient) -> None:
    created = await create_task(client, checklist_items=item_bodies(2))
    done = await change_status(client, created["id"], "done")

    reopened = await change_status(client, created["id"], "in_progress")

    assert [item["is_checked"] for item in reopened["checklist_items"]] == [True, True]
    assert reopened["checklist_items"] == done["checklist_items"]


async def test_patch_changes_only_the_requested_task(client: AsyncClient) -> None:
    task = await create_task(client, checklist_items=item_bodies(1))
    other_task = await create_task(client, checklist_items=item_bodies(1))

    await change_status(client, task["id"], "done")

    assert await get_task(client, other_task["id"]) == other_task


async def test_patch_changes_no_field_other_than_the_status(client: AsyncClient) -> None:
    created = await create_task(client, checklist_items=item_bodies(1))
    body = task_body(
        name="Another name",
        description="Another description",
        status="in_progress",
        checklist_items=[],
    )

    response = await client.patch(f"/tasks/{created['id']}/status", json=body)
    task = response.json()

    assert response.status_code == 200
    assert task == {**created, "status": "in_progress", "updated_on": task["updated_on"]}


@pytest.mark.parametrize(
    "body",
    [{"status": "archived"}, {"status": "NEW"}, {"status": ""}, {"status": None}, {}],
    ids=["unknown", "uppercase", "empty", "null", "left-out"],
)
async def test_patch_rejects_an_invalid_status_and_changes_nothing(
    client: AsyncClient, body: dict[str, object]
) -> None:
    created = await create_task(client)

    response = await client.patch(f"/tasks/{created['id']}/status", json=body)

    assert_invalid_fields(response, "status")
    assert await get_task(client, created["id"]) == created


async def test_patch_returns_404_problem_for_an_unknown_task(client: AsyncClient) -> None:
    response = await client.patch(f"/tasks/{UNKNOWN_TASK_ID}/status", json={"status": "done"})

    assert_problem(response, 404)
    assert response.json()["detail"] == f"Task not found: {UNKNOWN_TASK_ID}"


async def test_patch_rejects_an_invalid_id(client: AsyncClient) -> None:
    response = await client.patch("/tasks/abc/status", json={"status": "done"})

    assert_invalid_fields(response, "task_id")


@pytest.mark.parametrize("status", ["new", "in_progress", "done"])
async def test_deleted_task_can_be_fetched_with_its_items_as_they_were(
    client: AsyncClient, status: str
) -> None:
    items = [{"name": "Buy tickets", "is_checked": True}, {"name": "Pack"}]
    created = await create_task(client, status=status, checklist_items=items)

    await delete_task(client, created["id"])
    task = await get_task(client, created["id"])

    assert task == {**created, "status": "deleted", "updated_on": task["updated_on"]}
    assert updated_on(task) > updated_on(created)


async def test_delete_of_a_deleted_task_changes_nothing(client: AsyncClient) -> None:
    created = await create_task(client, checklist_items=item_bodies(1))

    await delete_task(client, created["id"])
    deleted = await get_task(client, created["id"])

    await delete_task(client, created["id"])

    assert await get_task(client, created["id"]) == deleted


async def test_delete_returns_404_problem_for_an_unknown_task(client: AsyncClient) -> None:
    response = await client.delete(f"/tasks/{UNKNOWN_TASK_ID}")

    assert_problem(response, 404)
    assert response.json()["detail"] == f"Task not found: {UNKNOWN_TASK_ID}"


async def test_delete_rejects_an_invalid_id(client: AsyncClient) -> None:
    response = await client.delete("/tasks/abc")

    assert_invalid_fields(response, "task_id")


@pytest.mark.parametrize("status", ["new", "in_progress"])
async def test_deleted_task_can_be_restored_with_its_checklist_progress(
    client: AsyncClient, status: str
) -> None:
    items = [{"name": "Buy tickets", "is_checked": True}, {"name": "Pack"}]
    created = await create_task(client, checklist_items=items)

    await delete_task(client, created["id"])

    restored = await change_status(client, created["id"], status)

    assert restored == {**created, "status": status, "updated_on": restored["updated_on"]}


async def test_delete_waiting_for_a_patch_to_deleted_changes_nothing(
    client: AsyncClient, competing_connection: AsyncConnection
) -> None:
    created = await create_task(client)

    async with asyncio.TaskGroup() as requests:
        await hold_task(competing_connection, created["id"])
        patch = requests.create_task(change_status(client, created["id"], "deleted"))

        await wait_for_blocked_writes(competing_connection, 1)
        requests.create_task(delete_task(client, created["id"]))
        await wait_for_blocked_writes(competing_connection, 2)
        await competing_connection.rollback()

    assert await get_task(client, created["id"]) == patch.result()


async def test_competing_patches_to_done_check_each_item_once(
    client: AsyncClient, competing_connection: AsyncConnection
) -> None:
    created = await create_task(client, checklist_items=item_bodies(3))

    async with asyncio.TaskGroup() as requests:
        await hold_task(competing_connection, created["id"])
        patches = [
            requests.create_task(change_status(client, created["id"], "done")) for _ in range(5)
        ]

        await wait_for_blocked_writes(competing_connection, len(patches))
        await competing_connection.rollback()

    tasks = sorted((patch.result() for patch in patches), key=updated_on)

    assert len({task["updated_on"] for task in tasks}) == len(patches)
    assert all(task["checklist_items"] == tasks[0]["checklist_items"] for task in tasks)
    assert await get_task(client, created["id"]) == tasks[-1]


async def test_patch_that_waited_is_updated_later_than_the_write_it_waited_for(
    client: AsyncClient, competing_connection: AsyncConnection
) -> None:
    created = await create_task(client, checklist_items=item_bodies(1))
    competing_write = text(
        "UPDATE tasks SET updated_on = clock_timestamp() WHERE id = :task_id RETURNING updated_on"
    )

    async with asyncio.TaskGroup() as requests:
        await hold_task(competing_connection, created["id"])
        patch = requests.create_task(change_status(client, created["id"], "done"))

        await wait_for_blocked_writes(competing_connection, 1)
        competing_updated_on = await competing_connection.scalar(
            competing_write, {"task_id": created["id"]}
        )

        await competing_connection.commit()

    task = patch.result()

    assert competing_updated_on is not None
    assert updated_on(task) > competing_updated_on
    assert updated_on(task["checklist_items"][0]) > competing_updated_on


async def test_put_edits_every_field_and_returns_the_full_task(client: AsyncClient) -> None:
    items = [{"name": "Buy tickets", "is_checked": True}, {"name": "Pack"}, {"name": "Leave"}]
    created = await create_task(client, checklist_items=items)
    renamed_item, _, checked_item = created["checklist_items"]

    response = await put_task(
        client,
        created["id"],
        name="Plan the holiday",
        description="Book everything for June",
        status="in_progress",
        checklist_items=[
            {"name": "Book a hotel"},
            {"id": checked_item["id"], "name": "Leave", "is_checked": True},
            {"id": renamed_item["id"], "name": "Buy train tickets", "is_checked": False},
            {"name": "Rent a car", "is_checked": True},
        ],
    )
    task = response.json()
    renamed, checked, first_added, second_added = task["checklist_items"]

    assert response.status_code == 200
    assert task == {
        "id": created["id"],
        "name": "Plan the holiday",
        "description": "Book everything for June",
        "status": "in_progress",
        "inserted_on": created["inserted_on"],
        "updated_on": task["updated_on"],
        "checklist_items": [
            {
                **renamed_item,
                "name": "Buy train tickets",
                "is_checked": False,
                "updated_on": renamed["updated_on"],
            },
            {**checked_item, "is_checked": True, "updated_on": checked["updated_on"]},
            {
                "id": first_added["id"],
                "name": "Book a hotel",
                "is_checked": False,
                "inserted_on": first_added["inserted_on"],
                "updated_on": first_added["updated_on"],
            },
            {
                "id": second_added["id"],
                "name": "Rent a car",
                "is_checked": True,
                "inserted_on": second_added["inserted_on"],
                "updated_on": second_added["updated_on"],
            },
        ],
    }
    assert checked_item["id"] < first_added["id"] < second_added["id"]
    assert await get_task(client, created["id"]) == task


@pytest.mark.parametrize("target", STATUSES)
@pytest.mark.parametrize("source", ["new", "in_progress"])
async def test_put_accepts_any_status(client: AsyncClient, source: str, target: str) -> None:
    created = await create_task(client, status=source)

    task = await edit_task(client, created["id"], status=target)

    assert task == {**created, "status": target, "updated_on": task["updated_on"]}
    assert await get_task(client, created["id"]) == task


async def test_put_to_deleted_saves_the_edit_and_deletes_the_task(client: AsyncClient) -> None:
    items = [{"name": "Buy tickets", "is_checked": True}, {"name": "Pack"}]
    created = await create_task(client, checklist_items=items)
    _, kept_item = created["checklist_items"]

    task = await edit_task(
        client,
        created["id"],
        name="Plan the holiday",
        status="deleted",
        checklist_items=[{"id": kept_item["id"], "name": "Pack"}, {"name": "Leave"}],
    )

    await delete_task(client, created["id"])

    assert task["name"] == "Plan the holiday"
    assert task["status"] == "deleted"
    assert [(item["name"], item["is_checked"]) for item in task["checklist_items"]] == [
        ("Pack", False),
        ("Leave", False),
    ]
    assert await get_task(client, created["id"]) == task
    assert created["id"] not in task_ids(await list_tasks(client))


async def test_put_trims_text(client: AsyncClient) -> None:
    created = await create_task(client, checklist_items=item_bodies(1))
    item_id = created["checklist_items"][0]["id"]

    task = await edit_task(
        client,
        created["id"],
        name="  Plan the holiday\t",
        description="\n Book  nothing ",
        checklist_items=[{"id": item_id, "name": "  Pack "}, {"name": "\tLeave\n"}],
    )

    assert task["name"] == "Plan the holiday"
    assert task["description"] == "Book  nothing"
    assert [item["name"] for item in task["checklist_items"]] == ["Pack", "Leave"]


async def test_put_accepts_text_at_the_length_limits_after_trimming(client: AsyncClient) -> None:
    name = "é" * 255
    description = "é" * 1000
    created = await create_task(client)

    task = await edit_task(
        client,
        created["id"],
        name=f"  {name}  ",
        description=f"  {description}  ",
        checklist_items=[{"name": f"  {name}  "}],
    )

    assert task["name"] == name
    assert task["description"] == description
    assert task["checklist_items"][0]["name"] == name


async def test_put_rejects_missing_fields_and_changes_nothing(client: AsyncClient) -> None:
    created = await create_task(client, checklist_items=item_bodies(1))
    item_id = created["checklist_items"][0]["id"]

    response = await client.put(
        f"/tasks/{created['id']}", json={"checklist_items": [{"id": item_id}]}
    )

    assert_invalid_fields(response, "name", "description", "status", "checklist_items.0.name")
    assert await get_task(client, created["id"]) == created


@pytest.mark.parametrize(
    ("overrides", "field"),
    [
        ({"name": " \t\n "}, "name"),
        ({"name": None}, "name"),
        ({"name": "null\0character"}, "name"),
        ({"name": "a" * 256}, "name"),
        ({"description": " \t\n "}, "description"),
        ({"description": None}, "description"),
        ({"description": "null\0character"}, "description"),
        ({"description": "a" * 1001}, "description"),
        ({"status": "archived"}, "status"),
        ({"status": "NEW"}, "status"),
        ({"status": None}, "status"),
        ({"checklist_items": None}, "checklist_items"),
        ({"checklist_items": item_bodies(21)}, "checklist_items"),
        ({"checklist_items": [{"name": " "}]}, "checklist_items.0.name"),
        ({"checklist_items": [{"name": "a" * 256}]}, "checklist_items.0.name"),
        (
            {"checklist_items": [{"name": "Pack", "is_checked": None}]},
            "checklist_items.0.is_checked",
        ),
        ({"checklist_items": [{"id": "first", "name": "Pack"}]}, "checklist_items.0.id"),
    ],
)
async def test_put_rejects_invalid_input_and_changes_nothing(
    client: AsyncClient, overrides: dict[str, object], field: str
) -> None:
    created = await create_task(client, checklist_items=item_bodies(2))
    valid_edit = {
        "name": "Plan the holiday",
        "description": "Book everything for June",
        "status": "done",
        "checklist_items": [{"name": "Replace every item"}],
    }

    response = await put_task(client, created["id"], **{**valid_edit, **overrides})

    assert_invalid_fields(response, field)
    assert await get_task(client, created["id"]) == created


async def test_put_returns_404_problem_for_an_unknown_task(client: AsyncClient) -> None:
    response = await put_task(client, UNKNOWN_TASK_ID)

    assert_problem(response, 404)
    assert response.json()["detail"] == f"Task not found: {UNKNOWN_TASK_ID}"


async def test_put_rejects_an_invalid_id(client: AsyncClient) -> None:
    response = await client.put("/tasks/abc", json=task_body(status="new"))

    assert_invalid_fields(response, "task_id")


async def test_put_without_checklist_items_leaves_the_checklist_unchanged(
    client: AsyncClient,
) -> None:
    items = [{"name": "Buy tickets", "is_checked": True}, {"name": "Pack"}]
    created = await create_task(client, checklist_items=items)

    task = await edit_task(client, created["id"], name="Plan the holiday")

    assert task == {**created, "name": "Plan the holiday", "updated_on": task["updated_on"]}


async def test_put_with_an_empty_checklist_removes_every_item(client: AsyncClient) -> None:
    created = await create_task(client, checklist_items=item_bodies(3))

    task = await edit_task(client, created["id"], checklist_items=[])

    assert task["checklist_items"] == []
    assert await get_task(client, created["id"]) == task


async def test_put_rejects_the_id_of_a_removed_item(client: AsyncClient) -> None:
    created = await create_task(client, checklist_items=item_bodies(2))
    removed_item, kept_item = [
        {"id": item["id"], "name": item["name"]} for item in created["checklist_items"]
    ]
    edited = await edit_task(client, created["id"], checklist_items=[kept_item])

    response = await put_task(client, created["id"], checklist_items=[kept_item, removed_item])

    assert_invalid_fields(response, "checklist_items.1.id")
    assert await get_task(client, created["id"]) == edited


@pytest.mark.parametrize("is_checked", [True, False])
async def test_put_keeps_is_checked_of_an_existing_item_when_left_out(
    client: AsyncClient, is_checked: bool
) -> None:
    items = [{"name": "Pack", "is_checked": is_checked}]
    created = await create_task(client, checklist_items=items)
    item_id = created["checklist_items"][0]["id"]

    task = await edit_task(
        client, created["id"], checklist_items=[{"id": item_id, "name": "Pack the bags"}]
    )
    item = task["checklist_items"][0]

    assert (item["id"], item["name"], item["is_checked"]) == (item_id, "Pack the bags", is_checked)


async def test_put_adds_an_item_sent_with_a_null_id(client: AsyncClient) -> None:
    created = await create_task(client, checklist_items=item_bodies(1))
    kept_item = created["checklist_items"][0]

    task = await edit_task(
        client, created["id"], checklist_items=[kept_item, {"id": None, "name": "Pack"}]
    )
    first_item, added_item = task["checklist_items"]

    assert first_item == kept_item
    assert added_item["id"] > kept_item["id"]
    assert (added_item["name"], added_item["is_checked"]) == ("Pack", False)


async def test_put_rejects_item_ids_of_another_task_and_changes_neither_task(
    client: AsyncClient,
) -> None:
    created = await create_task(client, checklist_items=item_bodies(2))
    other_task = await create_task(client, checklist_items=item_bodies(1))
    own_item_id = created["checklist_items"][0]["id"]
    other_item_id = other_task["checklist_items"][0]["id"]

    response = await put_task(
        client,
        created["id"],
        name="Plan the holiday",
        status="done",
        checklist_items=[
            {"name": "Leave"},
            {"id": own_item_id, "name": "Renamed", "is_checked": True},
            {"id": other_item_id, "name": "Belongs to another task"},
            {"id": UNKNOWN_ITEM_ID, "name": "Does not exist"},
        ],
    )

    assert_invalid_fields(response, "checklist_items.2.id", "checklist_items.3.id")
    assert await get_task(client, created["id"]) == created
    assert await get_task(client, other_task["id"]) == other_task


async def test_put_rejects_a_repeated_item_id_and_changes_nothing(client: AsyncClient) -> None:
    created = await create_task(client, checklist_items=item_bodies(2))
    item_id = created["checklist_items"][0]["id"]

    response = await put_task(
        client,
        created["id"],
        name="Plan the holiday",
        checklist_items=[
            {"id": item_id, "name": "First"},
            {"name": "Leave"},
            {"id": item_id, "name": "Second"},
        ],
    )

    assert_invalid_fields(response, "checklist_items.2.id")
    assert response.json()["detail"] == "Validation failed"
    assert await get_task(client, created["id"]) == created


async def test_put_accepts_20_checklist_items(client: AsyncClient) -> None:
    created = await create_task(client, checklist_items=item_bodies(20))
    kept_items = [
        {"id": item["id"], "name": item["name"]} for item in created["checklist_items"][10:]
    ]
    added_items = [{"name": f"Added step {number}"} for number in range(10)]

    task = await edit_task(client, created["id"], checklist_items=[*added_items, *kept_items])

    assert [item["name"] for item in task["checklist_items"]] == [
        item["name"] for item in [*kept_items, *added_items]
    ]
    assert await get_task(client, created["id"]) == task


async def test_put_changes_nothing_when_an_item_cannot_be_saved(
    client: AsyncClient, unsaveable_item: dict[str, object]
) -> None:
    created = await create_task(client, checklist_items=item_bodies(2))
    renamed_item = {"id": created["checklist_items"][0]["id"], "name": "Renamed"}

    response = await put_task(
        client,
        created["id"],
        name="Plan the holiday",
        status="done",
        checklist_items=[renamed_item, {"name": "Leave"}, unsaveable_item],
    )

    assert_problem(response, 500)
    assert await get_task(client, created["id"]) == created


async def test_put_to_done_checks_every_item_after_the_checklist_changes(
    client: AsyncClient,
) -> None:
    items = [{"name": "Buy tickets", "is_checked": True}, {"name": "Pack"}, {"name": "Leave"}]
    created = await create_task(client, checklist_items=items)
    checked_item, unchecked_item, _ = created["checklist_items"]

    task = await edit_task(
        client,
        created["id"],
        status="done",
        checklist_items=[
            {"id": checked_item["id"], "name": "Buy tickets", "is_checked": False},
            {"id": unchecked_item["id"], "name": "Pack"},
            {"name": "Book a hotel", "is_checked": False},
        ],
    )

    assert task["status"] == "done"
    assert [(item["name"], item["is_checked"]) for item in task["checklist_items"]] == [
        ("Buy tickets", True),
        ("Pack", True),
        ("Book a hotel", True),
    ]
    assert task["checklist_items"][0] == checked_item
    assert await get_task(client, created["id"]) == task


async def test_put_to_done_without_checklist_items_checks_every_item(client: AsyncClient) -> None:
    created = await create_task(client, checklist_items=item_bodies(2))

    task = await edit_task(client, created["id"], status="done")

    assert [item["is_checked"] for item in task["checklist_items"]] == [True, True]


async def test_put_that_checks_every_item_keeps_the_status(client: AsyncClient) -> None:
    created = await create_task(client, checklist_items=item_bodies(2))
    checked_items = [
        {"id": item["id"], "name": item["name"], "is_checked": True}
        for item in created["checklist_items"]
    ]

    task = await edit_task(client, created["id"], checklist_items=checked_items)

    assert [item["is_checked"] for item in task["checklist_items"]] == [True, True]
    assert task["status"] == "new"


@pytest.mark.parametrize("target", STATUSES)
@pytest.mark.parametrize("locked_status", ["done", "deleted"])
async def test_put_on_a_locked_task_returns_409_and_changes_nothing(
    client: AsyncClient, locked_status: str, target: str
) -> None:
    created = await create_task(client, checklist_items=item_bodies(2))
    locked = await change_status(client, created["id"], locked_status)

    response = await put_task(
        client,
        created["id"],
        name="Plan the holiday",
        status=target,
        checklist_items=[{"name": "Replace every item"}],
    )

    assert_problem(response, 409)
    assert f"is {locked_status}" in response.json()["detail"]
    assert await get_task(client, created["id"]) == locked


@pytest.mark.parametrize("locked_status", ["done", "deleted"])
async def test_put_without_a_real_change_on_a_locked_task_returns_409(
    client: AsyncClient, locked_status: str
) -> None:
    created = await create_task(client, checklist_items=item_bodies(2))
    locked = await change_status(client, created["id"], locked_status)

    response = await client.put(f"/tasks/{created['id']}", json=locked)

    assert_problem(response, 409)
    assert await get_task(client, created["id"]) == locked


async def test_put_with_an_unknown_item_id_on_a_locked_task_returns_409(
    client: AsyncClient,
) -> None:
    locked = await create_task(client, status="done")

    response = await put_task(
        client, locked["id"], checklist_items=[{"id": UNKNOWN_ITEM_ID, "name": "Pack"}]
    )

    assert_problem(response, 409)


@pytest.mark.parametrize("reopened_status", ["new", "in_progress"])
@pytest.mark.parametrize("locked_status", ["done", "deleted"])
async def test_put_works_after_a_locked_task_is_reopened(
    client: AsyncClient, locked_status: str, reopened_status: str
) -> None:
    created = await create_task(client, checklist_items=item_bodies(1))

    await change_status(client, created["id"], locked_status)
    await change_status(client, created["id"], reopened_status)

    task = await edit_task(client, created["id"], name="Plan the holiday", checklist_items=[])

    assert task["name"] == "Plan the holiday"
    assert task["checklist_items"] == []


async def test_put_without_a_real_change_updates_only_the_task(client: AsyncClient) -> None:
    items = [{"name": "Buy tickets", "is_checked": True}, {"name": "Pack"}]
    created = await create_task(client, checklist_items=items)

    response = await client.put(f"/tasks/{created['id']}", json=created)
    task = response.json()

    assert response.status_code == 200
    assert task == {**created, "updated_on": task["updated_on"]}
    assert updated_on(task) > updated_on(created)
    assert await get_task(client, created["id"]) == task


async def test_put_updates_the_time_of_the_task_and_of_the_changed_items_only(
    client: AsyncClient,
) -> None:
    created = await create_task(client, checklist_items=item_bodies(5))
    resent, resent_without_is_checked, renamed, checked, _ = created["checklist_items"]

    task = await edit_task(
        client,
        created["id"],
        checklist_items=[
            {"id": resent["id"], "name": resent["name"], "is_checked": False},
            {"id": resent_without_is_checked["id"], "name": resent_without_is_checked["name"]},
            {"id": renamed["id"], "name": "Renamed"},
            {"id": checked["id"], "name": checked["name"], "is_checked": True},
        ],
    )
    *unchanged_items, renamed_after, checked_after = task["checklist_items"]

    assert updated_on(task) > updated_on(created)
    assert unchanged_items == [resent, resent_without_is_checked]
    assert updated_on(renamed_after) > updated_on(renamed)
    assert updated_on(checked_after) > updated_on(checked)


@pytest.mark.parametrize("added_items", [[], item_bodies(1)], ids=["removed", "added"])
async def test_put_that_only_adds_or_removes_items_updates_the_task_and_no_kept_item(
    client: AsyncClient, added_items: list[dict[str, object]]
) -> None:
    created = await create_task(client, checklist_items=item_bodies(2))
    kept_items = created["checklist_items"] if added_items else created["checklist_items"][:1]

    task = await edit_task(client, created["id"], checklist_items=[*kept_items, *added_items])

    assert updated_on(task) > updated_on(created)
    assert len(task["checklist_items"]) == len(kept_items) + len(added_items)
    assert task["checklist_items"][: len(kept_items)] == kept_items


async def test_put_waiting_for_a_patch_to_done_returns_409_and_changes_nothing(
    client: AsyncClient, competing_connection: AsyncConnection
) -> None:
    created = await create_task(client, checklist_items=item_bodies(2))

    async with asyncio.TaskGroup() as requests:
        await hold_task(competing_connection, created["id"])
        patch = requests.create_task(change_status(client, created["id"], "done"))

        await wait_for_blocked_writes(competing_connection, 1)
        put = requests.create_task(
            put_task(client, created["id"], name="Plan the holiday", checklist_items=[])
        )

        await wait_for_blocked_writes(competing_connection, 2)
        await competing_connection.rollback()

    assert_problem(put.result(), 409)
    assert await get_task(client, created["id"]) == patch.result()


async def test_competing_puts_are_applied_one_after_another_and_the_last_one_wins(
    client: AsyncClient, competing_connection: AsyncConnection
) -> None:
    created = await create_task(client, checklist_items=item_bodies(2))

    async with asyncio.TaskGroup() as requests:
        await hold_task(competing_connection, created["id"])
        first_put = requests.create_task(
            edit_task(client, created["id"], name="First", checklist_items=item_bodies(20))
        )

        await wait_for_blocked_writes(competing_connection, 1)
        last_put = requests.create_task(
            edit_task(client, created["id"], name="Last", checklist_items=[{"name": "Leave"}])
        )

        await wait_for_blocked_writes(competing_connection, 2)
        await competing_connection.rollback()

    task = await get_task(client, created["id"])

    assert task == last_put.result()
    assert task["name"] == "Last"
    assert [item["name"] for item in task["checklist_items"]] == ["Leave"]
    assert updated_on(task) > updated_on(first_put.result())


@pytest.mark.usefixtures("no_other_tasks")
async def test_list_returns_a_page_of_tasks_without_checklist_items(client: AsyncClient) -> None:
    created = await create_task(client, checklist_items=item_bodies(2))
    expected_item = {key: value for key, value in created.items() if key != "checklist_items"}

    response = await client.get("/tasks")

    assert response.status_code == 200
    assert response.json() == {
        "items": [expected_item],
        "total": 1,
        "page": 0,
        "size": MAX_PAGE_SIZE,
    }


@pytest.mark.usefixtures("no_other_tasks")
async def test_list_is_empty_when_there_are_no_tasks(client: AsyncClient) -> None:
    page = await list_tasks(client)

    assert page == {"items": [], "total": 0, "page": 0, "size": MAX_PAGE_SIZE}


@pytest.mark.usefixtures("no_other_tasks")
async def test_list_leaves_out_only_deleted_tasks_by_default(client: AsyncClient) -> None:
    ids = {status: (await create_task(client))["id"] for status in STATUSES}

    for status, task_id in ids.items():
        await change_status(client, task_id, status)

    page = await list_tasks(client)

    assert task_ids(page) == [ids["done"], ids["in_progress"], ids["new"]]
    assert page["total"] == 3


@pytest.mark.usefixtures("no_other_tasks")
@pytest.mark.parametrize("status", STATUSES)
async def test_list_filters_by_one_status(client: AsyncClient, status: str) -> None:
    matching_ids: list[int] = []

    for task_status in [*STATUSES, *STATUSES]:
        task = await create_task(client)

        await change_status(client, task["id"], task_status)

        if task_status == status:
            matching_ids.append(task["id"])

    page = await list_tasks(client, status=status)

    assert task_ids(page) == matching_ids[::-1]
    assert {task["status"] for task in page["items"]} == {status}
    assert page["total"] == 2


@pytest.mark.usefixtures("no_other_tasks")
@pytest.mark.parametrize("filters", [{}, {"status": "new"}], ids=["default", "filtered"])
async def test_list_sorts_by_newest_creation_time_and_then_by_highest_id(
    client: AsyncClient, competing_connection: AsyncConnection, filters: dict[str, str]
) -> None:
    ids = [(await create_task(client))["id"] for _ in range(5)]
    newest_id, *tied_ids, oldest_id = ids
    set_inserted_on = text("UPDATE tasks SET inserted_on = :inserted_on WHERE id = :task_id")
    tied_time = datetime(2026, 5, 1, tzinfo=UTC)
    times = {
        newest_id: tied_time + timedelta(microseconds=1),
        **dict.fromkeys(tied_ids, tied_time),
        oldest_id: tied_time - timedelta(microseconds=1),
    }

    for task_id, inserted_on in times.items():
        await competing_connection.execute(
            set_inserted_on, {"task_id": task_id, "inserted_on": inserted_on}
        )

    await competing_connection.commit()

    expected_ids = [newest_id, *reversed(tied_ids), oldest_id]
    single_task_pages = [
        await list_tasks(client, page=number, size=1, **filters) for number in range(len(ids))
    ]

    assert task_ids(await list_tasks(client, **filters)) == expected_ids
    assert [task_id for page in single_task_pages for task_id in task_ids(page)] == expected_ids


@pytest.mark.usefixtures("no_other_tasks")
async def test_list_splits_matching_tasks_into_pages(client: AsyncClient) -> None:
    ids = [(await create_task(client, status="done"))["id"] for _ in range(5)]

    await create_task(client)

    pages = [await list_tasks(client, status="done", page=number, size=2) for number in range(4)]

    assert [task_ids(page) for page in pages] == [[ids[4], ids[3]], [ids[2], ids[1]], [ids[0]], []]
    assert [(page["total"], page["page"], page["size"]) for page in pages] == [
        (5, number, 2) for number in range(4)
    ]


@pytest.mark.usefixtures("no_other_tasks")
@pytest.mark.parametrize("number", [1, 2**31, 2**63])
async def test_list_page_past_the_end_is_empty_and_keeps_the_total(
    client: AsyncClient, number: int
) -> None:
    await create_task(client)

    page = await list_tasks(client, page=number)

    assert page == {"items": [], "total": 1, "page": number, "size": MAX_PAGE_SIZE}


@pytest.mark.usefixtures("no_other_tasks")
async def test_list_returns_up_to_200_tasks_by_default(
    client: AsyncClient, competing_connection: AsyncConnection
) -> None:
    await competing_connection.execute(
        text(
            "INSERT INTO tasks (name, description) "
            "SELECT 'Plan the trip', 'Book everything' FROM generate_series(1, :count)"
        ),
        {"count": MAX_PAGE_SIZE + 1},
    )
    await competing_connection.commit()

    default_page = await list_tasks(client)

    assert len(default_page["items"]) == MAX_PAGE_SIZE
    assert default_page["total"] == MAX_PAGE_SIZE + 1
    assert await list_tasks(client, size=MAX_PAGE_SIZE) == default_page


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("status", "archived"),
        ("status", "NEW"),
        ("status", ""),
        ("status", "new,done"),
        ("page", "-1"),
        ("page", "first"),
        ("size", "0"),
        ("size", "201"),
        ("size", "-1"),
        ("size", "all"),
    ],
)
async def test_list_rejects_an_invalid_parameter(
    client: AsyncClient, field: str, value: str
) -> None:
    response = await client.get("/tasks", params={field: value})

    assert_invalid_fields(response, field)


async def test_list_does_not_read_checklist_items(
    client: AsyncClient, competing_connection: AsyncConnection
) -> None:
    created = await create_task(client, checklist_items=item_bodies(2))

    await competing_connection.execute(text("LOCK TABLE checklist_items IN ACCESS EXCLUSIVE MODE"))

    async with asyncio.timeout(LOCK_WAIT_TIMEOUT_SECONDS):
        page = await list_tasks(client)

    assert created["id"] in task_ids(page)


async def test_list_runs_the_same_number_of_queries_for_any_number_of_tasks(
    client: AsyncClient, executed_queries: list[str]
) -> None:
    for _ in range(3):
        await create_task(client, checklist_items=item_bodies(2))

    executed_queries.clear()
    await list_tasks(client, size=1)
    small_page_query_count = len(executed_queries)

    executed_queries.clear()
    await list_tasks(client, size=3)

    assert len(executed_queries) == small_page_query_count > 0


async def test_openapi_describes_the_task_problem_responses(client: AsyncClient) -> None:
    paths = (await client.get("/openapi.json")).json()["paths"]
    create_responses = paths["/tasks"]["post"]["responses"]
    list_responses = paths["/tasks"]["get"]["responses"]
    task_responses = [
        paths["/tasks/{task_id}"]["get"]["responses"],
        paths["/tasks/{task_id}"]["put"]["responses"],
        paths["/tasks/{task_id}"]["delete"]["responses"],
        paths["/tasks/{task_id}/status"]["patch"]["responses"],
    ]

    for problem in (
        create_responses["422"],
        list_responses["422"],
        paths["/tasks/{task_id}"]["put"]["responses"]["409"],
        *(responses[status] for responses in task_responses for status in ("404", "422")),
    ):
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


async def test_openapi_publishes_no_is_checked_default_for_an_edited_item(
    client: AsyncClient,
) -> None:
    schemas = (await client.get("/openapi.json")).json()["components"]["schemas"]
    item_schema = schemas["UpdateChecklistItemRequest"]

    assert "default" not in item_schema["properties"]["is_checked"]
    assert "is_checked" not in item_schema["required"]
