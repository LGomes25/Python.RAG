from fastapi.testclient import TestClient

from src.config import Settings
from src.main import create_app


def test_health_nao_requer_banco() -> None:
    app = create_app(Settings(database_url=None))
    client = TestClient(app)

    response = client.get("/health")

    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_chat_exige_chave_servico() -> None:
    app = create_app(Settings(database_url=None, agent_api_key="service-secret"))
    client = TestClient(app)

    response = client.post("/chat", json={"message": "teste"})

    assert response.status_code == 401
