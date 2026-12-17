# Taskwell backend

Backend services in one uv workspace. The first service is `services/task-service`. Code shared by services is in `common`.

## Requirements

- Docker with Docker Compose
- [uv](https://docs.astral.sh/uv/), for running the API, migrations or tests outside Docker

## Configuration

Create your own environment file and replace the example passwords:

```bash
cp .env.example .env
```

`.env` is ignored by Git. `TASK_DB_PASSWORD` becomes part of the database URL, so use only letters, digits, `-` and `_` in it.

Compose uses the two passwords. The other variables configure the API when it runs outside Docker.

## Start with Docker

Host port 5432 must be free. If another PostgreSQL is using it, stop that one first.

```bash
docker compose up --build
```

This starts PostgreSQL, applies the migrations and then starts the API on port 8000:

- <http://localhost:8000/health/live> returns `200` while the process is running
- <http://localhost:8000/health/ready> returns `200` when the database answers, otherwise `503`
- <http://localhost:8000/docs> shows the API description

`docker compose down` stops everything and keeps the data. `docker compose down --volumes` also deletes the data.

## Run the API locally

The Docker API and the local API both use port 8000, so only one of them can run at a time. Stop the Docker API if it is running, then start PostgreSQL, apply the migrations and start the API:

```bash
docker compose stop task-service
docker compose up --detach --wait postgres
uv run --env-file .env alembic --config services/task-service/alembic.ini upgrade head
uv run --package task-service uvicorn task_service.main:create_app --factory --reload
```

Run these commands from the repository root, where `.env` is.

## Run the migrations

`docker compose up` applies them before the API starts. To apply them by hand, use Docker:

```bash
docker compose run --rm --build task-migrate
```

or uv, with PostgreSQL already running:

```bash
uv run --env-file .env alembic --config services/task-service/alembic.ini upgrade head
```

## Load the seed data

`tools/feed_tasks.sql` fills the database with 500 realistic tasks and their checklists. It never runs automatically.

**Warning:** the script first deletes everything in `task_db`, including tasks created by hand.

With PostgreSQL running and the migrations applied, run it from the repository root:

```bash
docker compose exec -T postgres psql -U task_service -d task_db -v ON_ERROR_STOP=1 < tools/feed_tasks.sql
```

You can run it again at any time. Each run leaves exactly 500 tasks, with IDs starting from 1. If a run fails, the previous data stays in place.

## Run the tests

Docker must be running. The tests start their own temporary PostgreSQL container and never use `task_db`.

Every test in the project:

```bash
uv run pytest
```

One service's tests:

```bash
uv run --package task-service pytest services/task-service
```

Static checks:

```bash
uv run ruff check .
uv run ruff format --check .
uv run pyright
```

## Use the API from Postman

With the API running, choose **Import** in Postman and enter `http://localhost:8000/openapi.json`.

## Databases

All services share one PostgreSQL container, `taskwell_v2`. Each service has its own database and a user that owns it, and that user cannot connect to another service's database.

To add a service, add a `create_service_database` line to `postgres/init/create-service-databases.sh` and pass the new password to the `postgres` service in `docker-compose.yml`.

PostgreSQL runs its first-startup scripts only on an empty volume. They do not run again when you change a script or a password in `.env`. On an existing volume, either create the new database and user by hand or recreate the volume with `docker compose down --volumes`, which deletes all data.
