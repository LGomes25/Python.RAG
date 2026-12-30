# Reche-IA

Microserviço independente em Python para conversação, consulta ao PostgreSQL e
RAG sobre documentos internos da MiCakes.

## Estado da Fase 1

- Estrutura de módulos criada.
- API FastAPI com `GET /health` e `POST /chat`.
- Fluxo LangGraph com recuperação RAG, roteamento e execução de ferramentas.
- RAG configurado para uso administrativo, sem recusas baseadas em políticas
  internas presentes nos documentos.
- Conexão PostgreSQL somente leitura.
- Interface Streamlit para testes internos.
- Documentação de arquitetura, testes, agentes e registro de interações.

O Gemini e o banco são carregados somente quando o endpoint `/chat` é chamado.
Assim, o health check pode ser validado sem credenciais.

## Arquitetura resumida

```text
React/TypeScript -> C#/.NET -> FastAPI -> LangGraph
                                         |- RAG (Chroma)
                                         |- Gemini API
                                         `- Tools -> PostgreSQL
```

Consulte [ARQUITETURA.md](./ARQUITETURA.md) para contratos, fluxo e decisões.

Para conectar o agente ao backend C#, ao frontend Vercel e ao banco Neon,
consulte [INTEGRACAO.md](./INTEGRACAO.md). O guia contém configurações locais,
variáveis de produção, CORS, contrato da API e checklist de publicação.

## Estrutura

```text
src/
  main.py           API FastAPI
  agent.py          fluxo LangGraph
  llm.py            cliente Gemini
  rag.py            Chroma + Sentence-Transformers
  tools.py          ferramentas de consulta
  database.py       PostgreSQL somente leitura
  prompts.py        prompts do agente
  streamlit_app.py  interface de teste
docs/
  AGENTES.md        papéis e responsabilidades
  REGISTRO_INTERACOES.md
  receitas/
  manuais/
  politicas/
tests/              testes focados
```

## Configuração

1. Crie o ambiente virtual:

```powershell
py -3.11 -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

2. Copie `.env.example` para `.env` e preencha os valores locais. A API carrega
   esse arquivo automaticamente com `python-dotenv`.
3. Não faça commit do `.env`.

Variáveis principais:

- `GEMINI_KEY`: chave da API Gemini.
- `GEMINI_MODEL_ID`: modelo Gemini; padrão `gemini-3.1-flash-lite`.
- `GEMINI_MAX_OUTPUT_TOKENS`: limite de tokens; padrão `256`.
- `GEMINI_HTTP_TIMEOUT_MS`: limite por requisição HTTP ao Gemini; padrão `30000`.
- `GEMINI_TEMPERATURE`: temperatura do modelo; padrão `0.2`.
- `HUGGINGFACEHUB_API_TOKEN`: token usado pelos embeddings do RAG.
- `DATABASE_URL`: URL PostgreSQL.
- `DATABASE_SCHEMA`: schema consultado; padrão `public`.
- `CHROMA_PERSIST_DIR`: diretório persistente do Chroma.
- `EMBEDDING_MODEL_ID`: modelo de embeddings.
- `CORS_ORIGINS`: origens separadas por vírgula.
- `AGENT_API_URL`: URL usada pelo Streamlit.
- `AGENT_API_KEY`: chave de serviço enviada pelo Streamlit e exigida em `POST /chat`.
- `HF_LOCAL_FILES_ONLY`: usa somente embeddings em cache; habilite após o
  primeiro download para evitar chamadas ao Hugging Face.

## Execução

API:

```powershell
uvicorn src.main:app --reload
```

Streamlit:

```powershell
streamlit run src/streamlit_app.py
```

Docker:

```powershell
docker build -t reche-ia .
docker run --env-file .env -p 8000:8000 reche-ia
```

## Endpoints

`GET /health`

Retorna status e identificador do modelo. Não acessa banco.

`POST /chat`

Exige o cabeçalho `X-Agent-Key`, configurado somente no serviço Python e no
backend C# (nunca no frontend).

```json
{
  "message": "Quais pedidos foram feitos esta semana?",
  "session_id": "opcional"
}
```

Resposta:

```json
{
  "response": "Resposta em português brasileiro",
  "tool_used": "consultar_pedidos",
  "error": null
}
```

## Indexação RAG

Os arquivos `.txt` e `.md` dentro de `docs/receitas`, `docs/manuais` e
`docs/politicas` podem ser indexados por um pequeno script:

```powershell
python -c "from src.rag import RAGStore; from src.config import Settings; s=Settings.from_env(); r=RAGStore(s.chroma_persist_dir,s.embedding_model_id); print(r.index_directory('docs'))"
```

## Testes

```powershell
pytest -q
python -m compileall -q src tests
```

Consulte [TESTES.md](./TESTES.md) para cobertura e critérios de aceite.

## Regras normativas

Toda alteração deve seguir [AGENTS.md](./AGENTS.md). Cada interação deve ser
registrada em [docs/REGISTRO_INTERACOES.md](./docs/REGISTRO_INTERACOES.md).
