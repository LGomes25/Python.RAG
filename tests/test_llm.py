from types import SimpleNamespace

import httpx
import pytest

from src.llm import GeminiLLM


class FakeModels:
    def __init__(self, text: str) -> None:
        self.text = text
        self.request: dict | None = None

    def generate_content(self, **kwargs) -> SimpleNamespace:
        self.request = kwargs
        return SimpleNamespace(text=self.text)


class FakeClient:
    def __init__(self, text: str) -> None:
        self.models = FakeModels(text)


def test_gemini_generate_envia_prompt_e_config() -> None:
    client = FakeClient("Resposta")
    llm = GeminiLLM(api_key="test", client=client)

    response = llm.generate("Olá")

    assert response == "Resposta"
    assert client.models.request["model"] == "gemini-3.1-flash-lite"
    assert client.models.request["contents"] == "Olá"
    assert client.models.request["config"].max_output_tokens == 256


def test_gemini_plan_ignora_texto_depois_do_json() -> None:
    client = FakeClient(
        '{"tool": null, "arguments": {}}\nTexto adicional'
    )
    llm = GeminiLLM(api_key="test", client=client)

    plan = llm.plan("Pergunta", "Contexto")

    assert plan == {"tool": None, "arguments": {}}
    assert client.models.request["config"].response_mime_type == "application/json"


def test_cliente_gemini_tem_timeout_e_retries_limitados(monkeypatch) -> None:
    client_options: dict = {}

    def fake_client(**kwargs):
        client_options.update(kwargs)
        return object()

    monkeypatch.setattr("google.genai.Client", fake_client)
    llm = GeminiLLM(api_key="test", http_timeout_ms=25_000)

    llm._load_client()

    http_options = client_options["http_options"]
    assert http_options.timeout == 25_000
    assert http_options.retry_options.attempts == 2
    assert http_options.retry_options.max_delay == 2.0


def test_gemini_timeout_e_convertido_em_erro_explicito() -> None:
    class TimeoutModels:
        def generate_content(self, **kwargs):
            raise httpx.ReadTimeout("request timed out")

    client = SimpleNamespace(models=TimeoutModels())
    llm = GeminiLLM(api_key="test", client=client, http_timeout_ms=20_000)

    with pytest.raises(RuntimeError, match="Timeout ao aguardar o Gemini"):
        llm.generate("Olá")
