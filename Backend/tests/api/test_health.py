from app.core.database import get_db_session


class WorkingSession:
    async def execute(self, statement):
        return None


async def test_health_returns_ok(client):
    response = await client.get("/api/v1/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


async def test_ready_returns_ok_when_database_answers(app, client):
    app.dependency_overrides[get_db_session] = lambda: WorkingSession()

    response = await client.get("/api/v1/health/ready")

    assert response.status_code == 200
    assert response.json()["database"] == "ok"


async def test_ready_returns_503_when_database_is_down(client):
    # conftest er DATABASE_URL port 1 e point kore, kichu shune na
    response = await client.get("/api/v1/health/ready")

    assert response.status_code == 503
    assert response.json()["error"]["code"] == "DATABASE_UNAVAILABLE"
