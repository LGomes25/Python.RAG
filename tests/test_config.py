from src.config import Settings


def test_from_env_carrega_dotenv(tmp_path, monkeypatch) -> None:
    monkeypatch.chdir(tmp_path)
    monkeypatch.delenv("DATABASE_URL", raising=False)
    monkeypatch.delenv("DATABASE_SCHEMA", raising=False)
    (tmp_path / ".env").write_text(
        "DATABASE_URL=postgresql://teste:senha@localhost:5432/confeitaria\n"
        "DATABASE_SCHEMA=app\n",
        encoding="utf-8",
    )

    settings = Settings.from_env()

    assert settings.database_url == (
        "postgresql://teste:senha@localhost:5432/confeitaria"
    )
    assert settings.database_schema == "app"


def test_from_env_carrega_gemini(tmp_path, monkeypatch) -> None:
    monkeypatch.chdir(tmp_path)
    monkeypatch.delenv("GEMINI_KEY", raising=False)
    monkeypatch.delenv("GEMINI_MODEL_ID", raising=False)
    monkeypatch.delenv("GEMINI_MAX_OUTPUT_TOKENS", raising=False)
    monkeypatch.delenv("GEMINI_HTTP_TIMEOUT_MS", raising=False)
    (tmp_path / ".env").write_text(
        "GEMINI_KEY=chave_teste\n"
        "GEMINI_MODEL_ID=gemini-test\n"
        "GEMINI_MAX_OUTPUT_TOKENS=128\n",
        encoding="utf-8",
    )

    settings = Settings.from_env()

    assert settings.gemini_key == "chave_teste"
    assert settings.gemini_model_id == "gemini-test"
    assert settings.gemini_max_output_tokens == 128
    assert settings.gemini_http_timeout_ms == 30_000
