"""Configuração centralizada do microserviço."""

from dataclasses import dataclass
import os
from pathlib import Path

from dotenv import load_dotenv


@dataclass(frozen=True)
class Settings:
    gemini_model_id: str = "gemini-3.1-flash-lite"
    gemini_key: str | None = None
    gemini_max_output_tokens: int = 256
    gemini_http_timeout_ms: int = 30_000
    gemini_temperature: float = 0.2
    embedding_model_id: str = "sentence-transformers/all-MiniLM-L6-v2"
    database_url: str | None = None
    database_schema: str = "public"
    chroma_persist_dir: str = "./chroma_db"
    api_host: str = "0.0.0.0"
    api_port: int = 8000
    cors_origins: tuple[str, ...] = ()
    agent_api_url: str = "http://localhost:8000"
    agent_api_key: str | None = None
    huggingface_token: str | None = None
    hf_local_files_only: bool = False

    @classmethod
    def from_env(cls) -> "Settings":
        load_dotenv(dotenv_path=Path.cwd() / ".env")
        hf_local_files_only = os.getenv(
            "HF_LOCAL_FILES_ONLY", "false"
        ).lower() in {"1", "true", "yes"}
        if hf_local_files_only:
            os.environ["HF_HUB_OFFLINE"] = "1"
        cors_origins = tuple(
            origin.strip()
            for origin in os.getenv("CORS_ORIGINS", "").split(",")
            if origin.strip()
        )
        return cls(
            gemini_model_id=os.getenv(
                "GEMINI_MODEL_ID", cls.gemini_model_id
            ),
            gemini_key=os.getenv("GEMINI_KEY"),
            gemini_max_output_tokens=int(
                os.getenv("GEMINI_MAX_OUTPUT_TOKENS", "256")
            ),
            gemini_http_timeout_ms=int(
                os.getenv("GEMINI_HTTP_TIMEOUT_MS", "30000")
            ),
            gemini_temperature=float(
                os.getenv("GEMINI_TEMPERATURE", "0.2")
            ),
            embedding_model_id=os.getenv(
                "EMBEDDING_MODEL_ID", cls.embedding_model_id
            ),
            database_url=os.getenv("DATABASE_URL"),
            database_schema=os.getenv("DATABASE_SCHEMA", "public"),
            chroma_persist_dir=os.getenv("CHROMA_PERSIST_DIR", "./chroma_db"),
            api_host=os.getenv("API_HOST", "0.0.0.0"),
            api_port=int(os.getenv("API_PORT", "8000")),
            cors_origins=cors_origins,
            agent_api_url=os.getenv("AGENT_API_URL", "http://localhost:8000"),
            agent_api_key=os.getenv("AGENT_API_KEY"),
            huggingface_token=os.getenv("HUGGINGFACEHUB_API_TOKEN"),
            hf_local_files_only=hf_local_files_only,
        )

