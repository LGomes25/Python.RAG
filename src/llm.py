"""Cliente Gemini para o agente Reche-IA."""

import json
from typing import Any, Protocol


class LLMClient(Protocol):
    def plan(self, question: str, rag_context: str) -> dict[str, Any]: ...

    def generate(self, prompt: str) -> str: ...


class GeminiLLM:
    def __init__(
        self,
        api_key: str,
        model_id: str = "gemini-3.1-flash-lite",
        max_output_tokens: int = 256,
        temperature: float = 0.2,
        client: Any | None = None,
        http_timeout_ms: int = 30_000,
    ) -> None:
        if not api_key:
            raise RuntimeError("GEMINI_KEY não configurada.")
        if http_timeout_ms < 1:
            raise ValueError("http_timeout_ms deve ser maior que zero.")
        self.model_id = model_id
        self.api_key = api_key
        self.max_output_tokens = max_output_tokens
        self.temperature = temperature
        self._client = client
        self.http_timeout_ms = http_timeout_ms

    def _load_client(self) -> Any:
        if self._client is not None:
            return self._client
        try:
            from google import genai
            from google.genai import types
        except ImportError as exc:
            raise RuntimeError("Dependência google-genai não instalada.") from exc
        self._client = genai.Client(
            api_key=self.api_key,
            http_options=types.HttpOptions(
                timeout=self.http_timeout_ms,
                retry_options=types.HttpRetryOptions(
                    attempts=2,
                    initial_delay=1.0,
                    max_delay=2.0,
                ),
            ),
        )
        return self._client

    def generate(
        self,
        prompt: str,
        max_output_tokens: int | None = None,
        json_response: bool = False,
    ) -> str:
        import httpx
        from google.genai import types
        from google.genai.errors import APIError

        client = self._load_client()
        config = types.GenerateContentConfig(
            temperature=self.temperature,
            max_output_tokens=max_output_tokens or self.max_output_tokens,
            response_mime_type="application/json" if json_response else None,
        )
        try:
            response = client.models.generate_content(
                model=self.model_id,
                contents=prompt,
                config=config,
            )
        except httpx.TimeoutException as exc:
            raise RuntimeError(
                f"Timeout ao aguardar o Gemini ({self.http_timeout_ms} ms)."
            ) from exc
        except APIError as exc:
            raise RuntimeError(f"Falha na API Gemini: {exc}") from exc
        if not response.text:
            raise RuntimeError("Gemini não retornou conteúdo.")
        return response.text.strip()

    def plan(self, question: str, rag_context: str) -> dict[str, Any]:
        from .prompts import ROUTER_PROMPT

        prompt = ROUTER_PROMPT.format(
            question=question,
            rag_context=rag_context or "Nenhum contexto recuperado.",
        )
        response = self.generate(
            prompt,
            max_output_tokens=128,
            json_response=True,
        )
        try:
            start = response.find("{")
            if start < 0:
                raise ValueError("JSON não encontrado")
            parsed, _ = json.JSONDecoder().raw_decode(response[start:])
        except (json.JSONDecodeError, ValueError) as exc:
            raise RuntimeError("O modelo não retornou um plano JSON válido.") from exc
        if not isinstance(parsed, dict):
            raise RuntimeError("Plano inválido: resposta deve ser um objeto.")
        if not isinstance(parsed.get("tool"), (str, type(None))):
            raise RuntimeError("Plano inválido: tool deve ser texto ou null.")
        if not isinstance(parsed.get("arguments", {}), dict):
            raise RuntimeError("Plano inválido: arguments deve ser um objeto.")
        return parsed

