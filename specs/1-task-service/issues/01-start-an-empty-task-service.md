# 01: Start an empty task service with one command

**What to build:** A developer clones the repository, runs one Docker Compose command, and gets a running task service with working health endpoints and a PostgreSQL database behind it. They can also run the API directly on their machine against the same database, and run the tests with one command. There are no task endpoints yet. The repository layout is ready for later services to join.

Spec: `specs/1-task-service/spec.md`, sections "Repository layout", "Technology", "Errors", "Health", "Docker and configuration", "Documentation" and "Testing Decisions". ADRs 0001 and 0002 apply.

**Blocked by:** None (can start immediately)

**Status:** ready-for-agent

Workspace

- [ ] The repository is one uv workspace with a single lock file, containing the `common` package and the task service
- [ ] `common` holds only what several services share; in this ticket, that is the error types and their handlers
- [ ] Settings come from environment variables; an example environment file is committed and real passwords are not

Docker

- [ ] One Compose command starts PostgreSQL, then a one-off Alembic migration job, then the API, each waiting for the previous one to be ready or finished
- [ ] PostgreSQL uses `postgres:18-alpine` in a container named `taskwell_v2` on host port 5432, and its data survives container restarts
- [ ] First startup creates `task_db` and a database user that owns it; the service connects as that user, not as the server administrator
- [ ] The first-startup setup lets a later service add its own database and user, and no service's user can connect to another service's database
- [ ] The API is on host port 8000 and its container has no fixed name
- [ ] The API image runs as a non-root user and contains no tests or development dependencies
- [ ] The API also runs outside Docker with uv and Uvicorn against the Compose database

Health and errors

- [ ] `GET /health/live` returns `200` while the process is running
- [ ] `GET /health/ready` returns `200` when the database answers, otherwise `503`
- [ ] Errors use the RFC 9457 problem format with `type`, `title`, `status` and `detail`
- [ ] Unexpected failures return `500` without internal details, and the details are logged

Tests

- [ ] Tests call the HTTP API in-process against a temporary PostgreSQL container started by the test run, with the schema built by the Alembic migrations; they never connect to the developer's `task_db`
- [ ] Both health endpoints are tested, including readiness when the database is unavailable
- [ ] `uv run pytest` from the root runs every test in the project, and `uv run --package task-service pytest services/task-service` runs one service's tests

README

- [ ] A short README covers starting with Docker, running locally, running the migrations, running the tests, and importing the API description into Postman from `/openapi.json`
- [ ] It says that host port 5432 must be free, that only one of the Docker API and the local API can use port 8000 at a time, and that PostgreSQL runs its first-startup scripts only on an empty volume
