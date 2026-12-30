"""API FastAPI do microserviço Reche-IA."""

from functools import lru_cache
import hmac
from fastapi import FastAPI, Header, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from .agent import RecheIAAgent
from .config import Settings
from .database import PostgresDatabase
from .llm import GeminiLLM
from .rag import RAGStore
from .tools import ToolRegistry


class ChatRequest(BaseModel):
    message: str = Field(min_length=1)
    session_id: str | None = None


class ChatResponse(BaseModel):
    response: str
    tool_used: str | None = None
    error: str | None = None


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or Settings.from_env()
    app = FastAPI(title="Reche-IA", version="0.1.0")
    app.state.settings = settings

    if settings.cors_origins:
        app.add_middleware(
            CORSMiddleware,
            allow_origins=list(settings.cors_origins),
            allow_methods=["GET", "POST"],
            allow_headers=["*"],
        )

    @app.get("/health")
    def health() -> dict[str, str]:
        return {"status": "ok", "model": settings.gemini_model_id}

    @app.post("/chat", response_model=ChatResponse)
    def chat(
        request: ChatRequest,
        x_agent_key: str | None = Header(default=None, alias="X-Agent-Key"),
    ) -> ChatResponse:
        if not settings.agent_api_key:
            raise HTTPException(
                status_code=503,
                detail="AGENT_API_KEY não configurada.",
            )
        if x_agent_key is None or not hmac.compare_digest(
            x_agent_key, settings.agent_api_key
        ):
            raise HTTPException(status_code=401, detail="Credencial do agente inválida.")
        try:
            result = get_agent(settings).invoke(request.message)
        except (RuntimeError, ValueError) as exc:
            raise HTTPException(status_code=503, detail=str(exc)) from exc
        return ChatResponse(
            response=result.get("response", ""),
            tool_used=result.get("tool_name"),
            error=result.get("error"),
        )

    return app


@lru_cache
def get_agent(settings: Settings) -> RecheIAAgent:
    if not settings.database_url:
        raise RuntimeError("DATABASE_URL não configurada.")
    if not settings.gemini_key:
        raise RuntimeError("GEMINI_KEY não configurada.")
    llm = GeminiLLM(
        api_key=settings.gemini_key,
        model_id=settings.gemini_model_id,
        max_output_tokens=settings.gemini_max_output_tokens,
        temperature=settings.gemini_temperature,
        http_timeout_ms=settings.gemini_http_timeout_ms,
    )
    rag = RAGStore(
        settings.chroma_persist_dir,
        settings.embedding_model_id,
        token=settings.huggingface_token,
        local_files_only=settings.hf_local_files_only,
    )
    rag.index_directory("docs")
    database = PostgresDatabase(settings.database_url)
    tools = ToolRegistry(database, schema=settings.database_schema)
    return RecheIAAgent(llm=llm, rag=rag, tools=tools)


app = create_app()

