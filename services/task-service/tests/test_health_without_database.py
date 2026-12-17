import socket
from collections.abc import Iterator

import pytest
from httpx import AsyncClient
from sqlalchemy import make_url


@pytest.fixture
def silent_port() -> Iterator[int]:
    with socket.create_server(("127.0.0.1", 0)) as server:
        yield server.getsockname()[1]


@pytest.fixture(params=["unreachable", "silent", "wrong-password", "missing-database"])
def database_url(request: pytest.FixtureRequest, database_url: str, silent_port: int) -> str:
    url = make_url(database_url)
    unavailable_urls = {
        "unreachable": url.set(host="127.0.0.1", port=1),
        "silent": url.set(host="127.0.0.1", port=silent_port),
        "wrong-password": url.set(password="wrong"),
        "missing-database": url.set(database="missing"),
    }

    return unavailable_urls[request.param].render_as_string(hide_password=False)


async def test_readiness_returns_503_problem(client: AsyncClient) -> None:
    response = await client.get("/health/ready")

    assert response.status_code == 503
    assert response.headers["content-type"] == "application/problem+json"
    assert response.json() == {
        "type": "about:blank",
        "title": "Service Unavailable",
        "status": 503,
        "detail": "Database is not available",
    }


async def test_liveness_still_returns_200(client: AsyncClient) -> None:
    response = await client.get("/health/live")

    assert response.status_code == 200
