# Integração local e produção

Este documento mostra como conectar o Reche-IA ao sistema principal.

## Fluxo recomendado

```text
Vercel (React/TypeScript)
  -> Render (backend C#)
  -> Render (Reche-IA / FastAPI)
     -> Neon (PostgreSQL)
     -> Gemini API
     -> RAG (documentos internos)
```

O frontend não deve guardar a chave Gemini nem chamar o agente diretamente.
O backend C# deve chamar o agente e aplicar autenticação, logs e regras do
produto.

## Contrato da API

Health check:

```text
GET /health
```

Resposta:

```json
{
  "status": "ok",
  "model": "gemini-3.1-flash-lite"
}
```

Chat:

```text
POST /chat
Content-Type: application/json
```

Corpo:

```json
{
  "message": "Quais pedidos foram feitos hoje?",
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

Atualmente `session_id` é recebido, mas o histórico não é persistido.

## Configuração local

No diretório do projeto:

```powershell
Copy-Item .env.example .env
py -3.11 -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

Preencha o `.env`:

```dotenv
GEMINI_KEY=sua_chave
GEMINI_MODEL_ID=gemini-3.1-flash-lite
GEMINI_MAX_OUTPUT_TOKENS=256
GEMINI_TEMPERATURE=0.2

DATABASE_URL=postgresql://usuario:senha@localhost:5432/confeitaria
DATABASE_SCHEMA=public

EMBEDDING_MODEL_ID=sentence-transformers/all-MiniLM-L6-v2
CHROMA_PERSIST_DIR=./chroma_db
HF_LOCAL_FILES_ONLY=false

CORS_ORIGINS=http://localhost:3000
AGENT_API_URL=http://localhost:8000
```

Use `CORS_ORIGINS` somente quando o navegador chamar o agente diretamente.
Se o frontend chama o backend C#, o C# faz a chamada ao agente no servidor e
não é necessário liberar CORS para o agente.

Inicie:

```powershell
uvicorn src.main:app --reload --host 0.0.0.0 --port 8000
```

Teste:

```powershell
Invoke-RestMethod http://localhost:8000/health

$body = @{ message = "Quais são as receitas disponíveis?" } | ConvertTo-Json
Invoke-RestMethod http://localhost:8000/chat `
  -Method Post -ContentType "application/json" -Body $body
```

## Onde hospedar cada parte

Use uma plataforma para cada responsabilidade:

| Parte | Plataforma recomendada | Motivo |
| --- | --- | --- |
| Frontend React/TypeScript | Vercel | CDN global e deploy contínuo |
| Backend C# | Render | Serviço contínuo e conexão segura com o agente |
| Reche-IA Python/FastAPI | Render | Executa o Dockerfile e permite escala separada |
| PostgreSQL | Neon | Banco gerenciado com URL HTTPS/SSL |
| Modelo de linguagem | Gemini API | Modelo remoto; não exige GPU no Render |

Crie um **Web Service separado** no Render para o Reche-IA. Não hospede o
agente na Vercel nem no Neon.

Arquitetura recomendada:

```text
Vercel (React)
  -> Backend C# no Render
  -> Reche-IA Python/FastAPI no Render
       -> Neon PostgreSQL
       -> Gemini API
       -> Chroma persistente no Render
```

O frontend não deve guardar a chave Gemini nem a URL do banco. O backend C#
deve validar o usuário e chamar o Reche-IA.

Para melhor desempenho:

- Mantenha C#, Reche-IA e Neon na mesma região geográfica.
- Use um plano pago do Render para o Reche-IA quando cold starts forem
  inaceitáveis.
- Configure timeout de pelo menos 180 segundos no C#.
- Use `gemini-3.1-flash-lite` e `GEMINI_MAX_OUTPUT_TOKENS=256`.
- Use um Persistent Disk no Render para o Chroma.

## Configuração em produção no Render

Crie um Web Service no Render usando o `Dockerfile` deste projeto.

Configure estas variáveis no ambiente do Render:

| Variável | Valor recomendado |
| --- | --- |
| `GEMINI_KEY` | Chave Gemini do projeto |
| `GEMINI_MODEL_ID` | `gemini-3.1-flash-lite` |
| `GEMINI_MAX_OUTPUT_TOKENS` | `256` |
| `GEMINI_TEMPERATURE` | `0.2` |
| `DATABASE_URL` | URL do Neon, com `sslmode=require` |
| `DATABASE_SCHEMA` | Schema do sistema, normalmente `public` |
| `EMBEDDING_MODEL_ID` | `sentence-transformers/all-MiniLM-L6-v2` |
| `CHROMA_PERSIST_DIR` | `/var/data/chroma_db` |
| `HF_LOCAL_FILES_ONLY` | `false` |
| `HUGGINGFACEHUB_API_TOKEN` | Opcional; use somente se o embedding exigir autenticação |
| `CORS_ORIGINS` | Domínio do Vercel, somente para acesso direto |

Exemplo de URL Neon:

```text
postgresql://usuario:senha@host.neon.tech/database?sslmode=require
```

Não registre a senha ou a chave Gemini em código ou documentação.

Configure o health check do Render como:

```text
/health
```

O comando do container já inicia o FastAPI na porta 8000:

```text
uvicorn src.main:app --host 0.0.0.0 --port 8000
```

Se o Render usar porta diferente, ajuste o comando e a configuração do serviço.
As variáveis `API_HOST` e `API_PORT` existentes no `.env.example` não alteram
o comando do Docker; a porta é definida pelo comando de inicialização.

### Persistência do Chroma no Render

Crie um **Persistent Disk** no Web Service do Reche-IA e monte-o em:

```text
/var/data
```

Configure:

```text
CHROMA_PERSIST_DIR=/var/data/chroma_db
```

Não use `/tmp/chroma_db` em produção: o Render pode remover esse diretório
quando o serviço reiniciar ou substituir a instância.

## Conectar o backend C#

No C# do Render, configure uma variável de ambiente:

```text
AGENT_URL=https://seu-agente.onrender.com
```

Exemplo mínimo:

```csharp
httpClient.Timeout = TimeSpan.FromSeconds(180);

var response = await httpClient.PostAsJsonAsync(
    $"{agentUrl}/chat",
    new { message = userMessage }
);

response.EnsureSuccessStatusCode();
var result = await response.Content.ReadFromJsonAsync<AgentResponse>();
```

Defina `AgentResponse` com `Response`, `ToolUsed` e `Error`.
Trate `503` como indisponibilidade temporária do Gemini ou do banco.

Use `AGENT_URL` apenas no backend C#. Não coloque a URL ou a chave Gemini em
variáveis públicas do frontend Vercel.

Para o frontend Vercel:

```text
Vercel -> backend C# Render -> agente Python Render
```

Se o frontend chama o agente diretamente, configure:

```text
CORS_ORIGINS=https://seu-front.vercel.app
```

Para vários domínios, separe por vírgula:

```text
CORS_ORIGINS=https://app.vercel.app,https://preview.vercel.app
```

Use origens exatas, sem barra final.

## Conectar o banco Neon

O agente usa `DATABASE_URL` para executar consultas somente leitura.

As ferramentas atuais esperam estas tabelas e colunas:

| Tabela | Colunas mínimas |
| --- | --- |
| `pedidos` | `id`, `cliente_id`, `status`, `data_pedido`, `valor_total` |
| `estoque` | `produto_id`, `quantidade`, `unidade`, `atualizado_em` |
| `clientes` | `id`, `nome`, `telefone`, `email`, `ativo` |
| `itens_pedido` | `produto_id`, `data_pedido`, `quantidade` |
| `orcamentos` | `id`, `cliente_id`, `status`, `data_orcamento`, `valor_total` |

Além dessas ferramentas fixas, o agente pode usar `listar_entidades` e
`consultar_dados` para descobrir e consultar tabelas reais do schema. Isso
permite acesso a receitas, compras, insumos, produção e documentação armazenada
no PostgreSQL sem criar uma consulta SQL livre.

Se o banco real tiver nomes diferentes, ajuste `src/tools.py` e documente a
mudança em `ARQUITETURA.md`. Não altere os nomes de tabelas no C# ou no banco
sem validar todas as consultas.

## Conectar documentos ao RAG

Coloque documentos `.txt` ou `.md` dentro de:

```text
docs/receitas/
docs/manuais/
docs/politicas/
```

Ao iniciar o primeiro `/chat`, o agente indexa `docs/` no Chroma.

Em produção, `/tmp/chroma_db` é temporário e pode ser apagado em reinícios.
Para persistência entre reinícios, monte um disco persistente no Render e
aponte `CHROMA_PERSIST_DIR` para esse disco.

## Segurança mínima

- Mantenha `GEMINI_KEY` somente no ambiente do Render.
- Mantenha `DATABASE_URL` somente no ambiente do Render.
- Não exponha a chave Gemini no frontend Vercel.
- Use HTTPS nas URLs de produção.
- O backend C# deve validar usuário e autorização antes de chamar o agente.
- O agente atual não possui autenticação própria; o C# deve ser o intermediário
  confiável.
- Não registre valores completos de credenciais ou dados pessoais.

## Checklist antes de publicar

1. O `/health` do agente responde em HTTPS.
2. O backend C# consegue chamar `/chat`.
3. O frontend Vercel consegue chamar o backend C#.
4. `DATABASE_URL` aponta para o Neon e `sslmode=require`.
5. Todas as tabelas esperadas existem no Neon.
6. `GEMINI_KEY` está configurada no Render.
7. O domínio do Vercel está em `CORS_ORIGINS`, se houver acesso direto.
8. A primeira pergunta de teste retorna uma resposta do Gemini.
9. Uma pergunta sobre receitas retorna conteúdo do RAG.
10. Uma pergunta de banco retorna dados reais do Neon.

