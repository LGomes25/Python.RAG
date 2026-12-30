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
X-Agent-Key: <chave de serviço compartilhada com o backend C#>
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
GEMINI_HTTP_TIMEOUT_MS=30000
GEMINI_TEMPERATURE=0.2

DATABASE_URL=postgresql://usuario:senha@localhost:5432/confeitaria_dev
DATABASE_SCHEMA=public

EMBEDDING_MODEL_ID=sentence-transformers/all-MiniLM-L6-v2
CHROMA_PERSIST_DIR=./chroma_db
HF_LOCAL_FILES_ONLY=false

CORS_ORIGINS=
AGENT_API_URL=http://localhost:8000
AGENT_API_KEY=
```

Gere uma chave com `python -c "import secrets; print(secrets.token_urlsafe(32))"`
e armazene-a no `.env` local e nos segredos do backend C#. Configure a mesma
`AGENT_API_KEY` nos dois serviços; ela não deve ser enviada pelo frontend.
Como o navegador chama o backend C#, mantenha `CORS_ORIGINS` vazio.

O cliente Gemini limita cada chamada HTTP a 30 segundos e faz no máximo duas
tentativas quando recebe erros transitórios como `503`. A interface Streamlit
aguarda até 180 segundos pelo fluxo completo (RAG, roteamento e resposta); se o
provedor continuar indisponível, a API retorna o detalhe do erro em vez de
aguardar as cinco tentativas padrão do SDK.

Para a conexão local do banco, `DATABASE_URL` deve usar as mesmas credenciais
PostgreSQL da `ConnectionStrings:DefaultConnection` do backend
`ConfeitarIA.API`, ou uma conta dedicada com permissão somente de leitura. O
URI deve apontar para `localhost:5432/confeitaria_dev`; `DATABASE_SCHEMA` deve
ser `public`. Converta a connection string C# (`Host=...;Database=...`) para o
formato URI mostrado abaixo e aplique percent-encoding ao usuário/senha se
contiverem caracteres reservados. Depois de alterar o `.env` local, reinicie o
processo do agente para recarregar a configuração. Não compartilhe nem registre
o valor da URL ou a senha.

Inicie:

```powershell
uvicorn src.main:app --reload --host 0.0.0.0 --port 8000
```

Teste:

```powershell
Invoke-RestMethod http://localhost:8000/health

$body = @{ message = "Quais são as receitas disponíveis?" } | ConvertTo-Json
$agentKey = (Select-String '^AGENT_API_KEY=' .env).Line.Substring('AGENT_API_KEY='.Length)
Invoke-RestMethod http://localhost:8000/chat `
  -Method Post -ContentType "application/json" `
  -Headers @{ "X-Agent-Key" = $agentKey } -Body $body
Remove-Variable agentKey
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
| `AGENT_API_KEY` | Segredo aleatório compartilhado somente com o backend C# |
| `EMBEDDING_MODEL_ID` | `sentence-transformers/all-MiniLM-L6-v2` |
| `CHROMA_PERSIST_DIR` | `/var/data/chroma_db` |
| `HF_LOCAL_FILES_ONLY` | `false` |
| `HUGGINGFACEHUB_API_TOKEN` | Opcional; use somente se o embedding exigir autenticação |
| `CORS_ORIGINS` | Vazio; o backend C# chama o agente servidor-a-servidor |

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
httpClient.DefaultRequestHeaders.Add("X-Agent-Key", agentApiKey);

var response = await httpClient.PostAsJsonAsync(
    $"{agentUrl}/chat",
    new { message = userMessage }
);

response.EnsureSuccessStatusCode();
var result = await response.Content.ReadFromJsonAsync<AgentResponse>();
```

Defina `AgentResponse` com `Response`, `ToolUsed` e `Error`.
Trate `503` como indisponibilidade temporária do Gemini ou do banco.
Trate `401` como chave ausente/inválida e `503` com detalhe
`AGENT_API_KEY não configurada.` como configuração ausente no Reche-IA.

Use `AGENT_URL` apenas no backend C#. Não coloque a URL ou a chave Gemini em
variáveis públicas do frontend Vercel.

Para o frontend Vercel:

```text
Vercel -> backend C# Render -> agente Python Render
```

Não conecte o navegador diretamente ao agente: isso exporia a chave
`X-Agent-Key`. Mantenha CORS do agente vazio e use o backend C# como
intermediário.

## Conectar o PostgreSQL local ou Neon

O agente usa `DATABASE_URL` para consultas somente leitura no schema `public`.
No ambiente local, o backend ConfeitarIA e o agente apontam para
`localhost:5432/confeitaria_dev`. As credenciais precisam corresponder às do
backend (ou usar uma conta de banco separada com privilégio apenas `SELECT`);
ter o mesmo host e database não basta para autenticar. O agente abre cada
consulta em transação PostgreSQL `READ ONLY`.

Entidades de negócio mapeadas no EF Core e consultáveis:

| Tabela | Conteúdo |
| --- | --- |
| `insumos`, `registros_compra` | Insumos e compras registradas |
| `componentes`, `receitas_completas`, `itens_receita` | Receitas e composição |
| `produtos`, `produto_componentes`, `itens_extras_produto` | Produtos e composição |
| `precificacoes`, `historico_precificacao_produtos` | Preços atuais e histórico |
| `clientes_orcamento` | Vínculo entre cliente e usuário |
| `orcamentos`, `itens_orcamento` | Orçamentos e itens |
| `pedidos` | Status e observações de produção ligados a orçamento |

Tabelas Identity, tokens, endereços e códigos de verificação não são listadas
nem aceitas pela consulta genérica. A busca de cliente faz um join pontual com
`AspNetUsers` e seleciona somente nome, apelido, e-mail e telefone; não acessa
hashes, tokens ou outras colunas de autenticação.

O schema não contém saldo/movimentação de estoque nem recebimentos. Compras
registradas não representam saldo atual. A ferramenta de faturamento soma
valores de pedidos marcados como entregues, o que não comprova recebimento
financeiro. A previsão usa itens de orçamentos aprovados e é uma estimativa.

`listar_entidades` e `consultar_dados` operam somente sobre uma lista explícita
de tabelas de negócio, com filtros parametrizados e limite de 200 linhas. Cada
consulta também inicia em transação PostgreSQL `READ ONLY`. Recomenda-se usar
uma credencial de banco que tenha apenas privilégio `SELECT`.

Para agenda de produção, `consultar_pedidos` consolida pedido, status,
data/hora de entrega e itens do orçamento, incluindo descrição, quantidade e
nomes de produtos, receitas, componentes e insumos relacionados. O agente deve
usar essa consulta consolidada em vez de consultar apenas a tabela `pedidos`.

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
- Configure `AGENT_API_KEY` no Reche-IA e no C#; nunca no navegador.
- Não exponha a chave Gemini no frontend Vercel.
- Use HTTPS nas URLs de produção.
- O backend C# deve validar usuário e autorização antes de chamar o agente.
- O `/chat` exige `X-Agent-Key`; mantenha o C# como intermediário confiável,
  validando a autorização do usuário antes de chamar o agente.
- Não registre valores completos de credenciais ou dados pessoais.

## Checklist antes de publicar

1. O `/health` do agente responde em HTTPS.
2. O backend C# consegue chamar `/chat`.
3. O frontend Vercel consegue chamar o backend C#.
4. `DATABASE_URL` aponta para o Neon e `sslmode=require`.
5. Todas as tabelas esperadas existem no Neon.
6. `GEMINI_KEY` está configurada no Render.
7. O backend C# envia o cabeçalho `X-Agent-Key` sem expor o segredo ao browser.
8. A primeira pergunta de teste retorna uma resposta do Gemini.
9. Uma pergunta sobre receitas retorna conteúdo do RAG.
10. Uma pergunta de banco retorna dados reais do Neon.

