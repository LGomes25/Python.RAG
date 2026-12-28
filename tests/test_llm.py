from types import SimpleNamespace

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
