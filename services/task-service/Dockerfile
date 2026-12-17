FROM ghcr.io/astral-sh/uv:python3.14-trixie-slim AS build
WORKDIR /app
ENV UV_COMPILE_BYTECODE=1 UV_LINK_MODE=copy UV_PYTHON_DOWNLOADS=0
COPY pyproject.toml uv.lock ./
COPY common/pyproject.toml common/
COPY services/task-service/pyproject.toml services/task-service/
RUN uv sync --frozen --no-dev --no-install-workspace --package task-service
COPY common common
COPY services/task-service services/task-service
RUN uv sync --frozen --no-dev --no-editable --package task-service

FROM python:3.14-slim-trixie
RUN groupadd --system app && useradd --system --gid app app
WORKDIR /app
COPY --from=build /app/.venv .venv
COPY services/task-service/alembic.ini ./
COPY services/task-service/alembic alembic
ENV PATH=/app/.venv/bin:$PATH
USER app
EXPOSE 8000
CMD ["uvicorn", "task_service.main:create_app", "--factory", "--host", "0.0.0.0", "--port", "8000", "--no-access-log"]
