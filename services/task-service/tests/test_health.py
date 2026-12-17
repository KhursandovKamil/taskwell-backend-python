from httpx import AsyncClient


async def test_liveness_returns_200(client: AsyncClient) -> None:
    response = await client.get("/health/live")

    assert response.status_code == 200


async def test_openapi_describes_the_readiness_problem_response(client: AsyncClient) -> None:
    description = (await client.get("/openapi.json")).json()
    unavailable = description["paths"]["/health/ready"]["get"]["responses"]["503"]

    assert list(unavailable["content"]) == ["application/problem+json"]
    assert unavailable["content"]["application/problem+json"]["schema"]["required"] == [
        "type",
        "title",
        "status",
        "detail",
    ]


async def test_readiness_returns_200_when_database_answers(client: AsyncClient) -> None:
    response = await client.get("/health/ready")

    assert response.status_code == 200
