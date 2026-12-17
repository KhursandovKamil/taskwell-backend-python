import re
from collections import defaultdict
from collections.abc import AsyncIterator, Sequence
from pathlib import Path
from typing import Any

import pytest
from httpx import AsyncClient
from sqlalchemy import Row, func, select, text
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession, create_async_engine
from sqlalchemy.pool import NullPool
from testcontainers.community.postgres import PostgresContainer
from testcontainers.core.container import BytesExecResult

from common.models import NAME_MAX_LENGTH
from task_service.models import ChecklistItem, Task, TaskStatus
from task_service.models.task import DESCRIPTION_MAX_LENGTH

SEED_SCRIPT = (Path(__file__).parents[3] / "tools" / "feed_tasks.sql").read_text(encoding="utf-8")
SEED_SCRIPT_IN_CONTAINER = "/tmp/feed_tasks.sql"
SEEDED_TASK_COUNT = 500
COUNTER_OR_PLACEHOLDER = re.compile(r"\d|[{}#]|lorem|ipsum|placeholder", re.IGNORECASE)
HANDMADE_NAME = "Call the plumber back"


def run_seed_script(postgres: PostgresContainer) -> BytesExecResult:
    postgres.copy_into_container(SEED_SCRIPT.encode(), SEED_SCRIPT_IN_CONTAINER)

    return postgres.exec(
        [
            "psql",
            *("-U", postgres.username),
            *("-d", postgres.dbname),
            *("-v", "ON_ERROR_STOP=1"),
            *("-f", SEED_SCRIPT_IN_CONTAINER),
        ]
    )


def load_seed_data(postgres: PostgresContainer) -> None:
    result = run_seed_script(postgres)

    assert result.exit_code == 0, result.output.decode()


async def execute(engine: AsyncEngine, statement: str) -> None:
    async with engine.begin() as connection:
        await connection.execute(text(statement))


async def insert_handmade_task(engine: AsyncEngine) -> None:
    async with AsyncSession(engine) as session, session.begin():
        session.add(
            Task(
                name=HANDMADE_NAME,
                description=HANDMADE_NAME,
                checklist_items=[ChecklistItem(name=HANDMADE_NAME)],
            )
        )


async def fetch_tasks_and_items(
    engine: AsyncEngine,
) -> tuple[Sequence[Task], Sequence[ChecklistItem]]:
    async with AsyncSession(engine, expire_on_commit=False) as session:
        tasks = (await session.scalars(select(Task).order_by(Task.id))).all()
        items = (await session.scalars(select(ChecklistItem).order_by(ChecklistItem.id))).all()

        return tasks, items


async def fetch_stored_rows(engine: AsyncEngine) -> list[Sequence[Row[Any]]]:
    async with engine.connect() as connection:
        return [
            (await connection.execute(text(f"SELECT * FROM {table} ORDER BY id"))).all()
            for table in ("tasks", "checklist_items")
        ]


@pytest.fixture
async def engine(database_url: str) -> AsyncIterator[AsyncEngine]:
    engine = create_async_engine(database_url, poolclass=NullPool)

    yield engine

    await execute(engine, "TRUNCATE checklist_items, tasks")
    await engine.dispose()


@pytest.fixture
async def engine_after_two_runs(
    engine: AsyncEngine, postgres_container: PostgresContainer
) -> AsyncEngine:
    for _ in range(2):
        await insert_handmade_task(engine)
        load_seed_data(postgres_container)

    return engine


async def test_second_run_leaves_exactly_500_tasks_with_ids_from_1(
    engine_after_two_runs: AsyncEngine,
) -> None:
    tasks, items = await fetch_tasks_and_items(engine_after_two_runs)

    assert [task.id for task in tasks] == list(range(1, SEEDED_TASK_COUNT + 1))
    assert [item.id for item in items] == list(range(1, len(items) + 1))
    assert HANDMADE_NAME not in {row.name for row in [*tasks, *items]}


async def test_every_task_has_5_to_10_different_checklist_items(
    engine_after_two_runs: AsyncEngine,
) -> None:
    tasks, items = await fetch_tasks_and_items(engine_after_two_runs)
    names_by_task: defaultdict[int, list[str]] = defaultdict(list)

    for item in items:
        names_by_task[item.task_id].append(item.name)

    assert names_by_task.keys() == {task.id for task in tasks}
    assert {len(names) for names in names_by_task.values()} == set(range(5, 11))
    assert all(len(set(names)) == len(names) for names in names_by_task.values())


async def test_text_is_unique_trimmed_within_limits_and_without_counters(
    engine_after_two_runs: AsyncEngine,
) -> None:
    tasks, items = await fetch_tasks_and_items(engine_after_two_runs)
    names = [row.name for row in [*tasks, *items]]
    descriptions = [task.description for task in tasks]
    texts = [*names, *descriptions]

    assert len({task.name.casefold() for task in tasks}) == SEEDED_TASK_COUNT
    assert all(value and value == value.strip() for value in texts)
    assert all(len(name) <= NAME_MAX_LENGTH for name in names)
    assert all(len(description) <= DESCRIPTION_MAX_LENGTH for description in descriptions)
    assert [value for value in texts if COUNTER_OR_PLACEHOLDER.search(value)] == []


async def test_statuses_match_their_checklists(engine_after_two_runs: AsyncEngine) -> None:
    tasks, items = await fetch_tasks_and_items(engine_after_two_runs)
    status_by_task = {task.id: task.status for task in tasks}
    checks_by_status: defaultdict[TaskStatus, list[bool]] = defaultdict(list)

    for item in items:
        checks_by_status[status_by_task[item.task_id]].append(item.is_checked)

    new_checks = checks_by_status[TaskStatus.NEW]

    assert checks_by_status.keys() == set(TaskStatus)
    assert all(checks_by_status[TaskStatus.DONE])
    assert sum(new_checks) < len(new_checks) / 2


async def test_dates_are_spread_over_the_last_six_months(
    engine: AsyncEngine, postgres_container: PostgresContainer
) -> None:
    async with AsyncSession(engine) as session:
        earliest, started_at = (
            await session.execute(select(func.now() - text("interval '6 months'"), func.now()))
        ).one()

    load_seed_data(postgres_container)

    async with AsyncSession(engine) as session:
        finished_at = (await session.execute(select(func.now()))).scalar_one()

    tasks, items = await fetch_tasks_and_items(engine)
    sixth = (started_at - earliest) / 6
    updated_on_by_task = {task.id: task.updated_on for task in tasks}

    assert {(task.inserted_on - earliest) // sixth for task in tasks} >= set(range(6))
    assert all(
        earliest <= row.inserted_on <= row.updated_on <= finished_at for row in [*tasks, *items]
    )
    assert all(item.updated_on <= updated_on_by_task[item.task_id] for item in items)


async def test_failed_run_keeps_the_previous_data(
    engine_after_two_runs: AsyncEngine, postgres_container: PostgresContainer
) -> None:
    engine = engine_after_two_runs

    await insert_handmade_task(engine)

    rows_before = await fetch_stored_rows(engine)

    await execute(
        engine,
        "ALTER TABLE checklist_items ADD CONSTRAINT reject_last_task "
        f"CHECK (task_id <> {SEEDED_TASK_COUNT}) NOT VALID",
    )

    try:
        result = run_seed_script(postgres_container)
    finally:
        await execute(engine, "ALTER TABLE checklist_items DROP CONSTRAINT reject_last_task")

    assert result.exit_code != 0
    assert "reject_last_task" in result.output.decode()
    assert await fetch_stored_rows(engine) == rows_before


async def test_api_returns_a_seeded_task(
    engine_after_two_runs: AsyncEngine, client: AsyncClient
) -> None:
    tasks, _ = await fetch_tasks_and_items(engine_after_two_runs)

    response = await client.get(f"/tasks/{tasks[0].id}")

    assert response.status_code == 200
    assert response.json()["name"] == tasks[0].name
    assert 5 <= len(response.json()["checklist_items"]) <= 10
