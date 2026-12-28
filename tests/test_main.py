from fastapi.testclient import TestClient

from src.config import Settings
from src.main import create_app


def test_health_nao_requer_banco() -> None:
    app = create_app(Settings(database_url=None))
    client = TestClient(app)

    response = client.get("/health")

    assert response.status_code == 200
    assert response.json()["status"] == "ok"
