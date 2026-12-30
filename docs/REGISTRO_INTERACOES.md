# Registro de interações

Cada interação que altera o projeto deve adicionar uma entrada, na ordem mais
recente primeiro. Não registrar tokens, senhas ou dados pessoais.

## 2026-12-30T12:32:27-03:00

- **Objetivo:** reiniciar a API local para carregar as alterações recentes das
  consultas e prompts do agente.
- **Arquivos alterados:** este registro.
- **Decisões:** o worker anterior havia iniciado às 11:54, antes das mudanças
  em `src/tools.py` e `src/prompts.py`. Ele foi encerrado e a API foi iniciada
  novamente com o Python do `.venv` e `uvicorn --reload`, na porta 8000.
- **Validações:** API reiniciada; `GET /health` respondeu HTTP 200 com o modelo
  configurado. O novo processo está monitorando os arquivos do projeto.
- **Pendências/riscos:** não foi feita chamada `/chat` para evitar uma chamada
  faturável ao Gemini; a próxima consulta do usuário confirma a resposta de
  ponta a ponta.

## 2026-12-30T12:23:01-03:00

- **Objetivo:** corrigir a agenda de produção para retornar os itens e prazos
  dos pedidos e assegurar que o agente use os dados disponíveis.
- **Arquivos alterados:** `src/tools.py`, `src/prompts.py`,
  `tests/test_tools.py`, `ARQUITETURA.md`, `INTEGRACAO.md` e este registro.
- **Decisões:** `consultar_pedidos` consolida pedido, orçamento, data/hora de
  entrega e itens com suas quantidades e referências a produtos, receitas,
  componentes e insumos. O roteador e o prompt de resposta foram orientados a
  usar esses dados, sem solicitar permissão que não falta. A allowlist segue
  somente leitura e exclui autenticação, tokens, códigos de verificação e
  endereços; não foi necessário alterar o app nem conceder acesso irrestrito.
- **Validações:** consulta real ao PostgreSQL local confirmou 4 pedidos, 6
  itens e datas de entrega nos 4 pedidos; `pytest -q` (21 testes),
  `compileall -q src tests` e `git diff --check` passaram.
- **Pendências/riscos:** nenhum para gerar a agenda com os dados atualmente
  registrados; o resultado depende de os itens e prazos estarem preenchidos no
  banco.

## 2026-12-30T11:51:26-03:00

- **Objetivo:** identificar e corrigir o timeout de 120 segundos entre o
  Streamlit e o endpoint `/chat`.
- **Arquivos alterados:** `src/config.py`, `src/llm.py`, `src/main.py`,
  `src/streamlit_app.py`, `tests/test_config.py`, `tests/test_llm.py`,
  `tests/test_streamlit_app.py`, `.env.example`, `README.md`,
  `ARQUITETURA.md`, `INTEGRACAO.md` e este registro.
- **Decisões:** duas chamadas sintéticas ao `/chat` retornaram `503 UNAVAILABLE`
  do Gemini, com mensagem de alta demanda; o RAG local levou 10,9 segundos. O
  SDK tinha até cinco tentativas padrão. Configurados timeout HTTP de 30
  segundos e no máximo duas tentativas por chamada; o Streamlit agora aguarda
  até 180 segundos e apresenta o detalhe HTTP do agente. Timeouts do SDK agora
  viram erro 503 explícito. O modelo foi mantido, sem fallback que pudesse
  alterar custo ou comportamento.
- **Validações:** 20 testes passaram; `compileall` e `git diff --check`
  passaram; o worker Uvicorn foi recarregado, `/health` do agente e a página
  Streamlit responderam HTTP 200. Nenhuma chamada Gemini foi feita após as
  alterações.
- **Pendências/riscos:** o Gemini pode continuar retornando 503 enquanto a
  capacidade do provedor estiver alta; nesse caso a interface mostrará o erro
  explícito, sem aguardar o retry prolongado padrão.

## 2026-12-30T11:33:09-03:00

- **Objetivo:** atualizar a configuração local do Reche-IA para autenticar no
  PostgreSQL usado pelo ConfeitarIA.
- **Arquivos alterados:** `.env` local (somente `DATABASE_URL`) e este registro.
- **Decisões:** a URL foi montada a partir de
  `ConnectionStrings:DefaultConnection` do backend, com credenciais codificadas
  para URI e sem exibir ou registrar os valores.
- **Validações:** conexão PostgreSQL em transação `READ ONLY` confirmada para
  `confeitaria_dev`, schema `public`; `Settings.from_env`, descoberta de 14
  tabelas e consulta de cliente também passaram.
- **Pendências/riscos:** a porta 8000 aceita TCP, mas `/health` expirou na
  verificação; reiniciar/recuperar a API para carregar a configuração atualizada
  e confirmar o endpoint.

## 2026-12-30T11:26:33-03:00

- **Objetivo:** conectar e validar o Reche-IA com o PostgreSQL local usado pelo
  ConfeitarIA, sem alterar o projeto do app nem expor credenciais.
- **Arquivos alterados:** `src/tools.py`, `tests/test_tools.py`,
  `.env.example`, `INTEGRACAO.md` e este registro.
- **Decisões:** confirmado que app e agente apontam para
  `localhost:5432/confeitaria_dev`, schema `public`; as credenciais atuais do
  `.env` do agente divergem da senha do backend e, por regra, o `.env` não foi
  alterado. Corrigido o escaping de `%` na consulta de clientes, que fazia o
  psycopg2 rejeitar a parametrização.
- **Validações:** acesso de leitura usando a connection string do backend
  confirmado; 14 tabelas de negócio descobertas e as oito ferramentas
  administrativas verificadas contra o banco após a correção; 17 testes,
  `compileall` e `git diff --check` passaram.
- **Pendências/riscos:** atualizar manualmente `DATABASE_URL` no `.env` local
  do agente com credenciais iguais às do app (ou um usuário PostgreSQL
  somente-leitura) e reiniciar a API; validar novamente as consultas após essa
  atualização. Nenhum arquivo do ConfeitarIA foi modificado.

## 2026-12-30T11:10:42-03:00

- **Objetivo:** ler o projeto e criar o ambiente virtual local `.venv` com as
  dependências instaladas, sem alterar código-fonte nem `.env`.
- **Arquivos alterados:** apenas este registro (`docs/REGISTRO_INTERACOES.md`)
  e a criação do diretório local `.venv` (ignorado pelo Git).
- **Decisões:** como Python 3.11 não estava instalado nesta máquina (apenas
  3.12.10, 3.14.2 e 3.14.3), o `.venv` foi criado com Python 3.12.10 por
  atender ao requisito Python 3.11+ e oferecer melhor compatibilidade de wheels
  com `torch`, `chromadb` e `sentence-transformers`. Nenhum código ou `.env`
  foi modificado.
- **Validações:** `pip` atualizado para `26.3.1`; `pip install -r requirements.txt`
  concluído sem erros; `pip check` sem dependências quebradas; `compileall -q src tests`
  e `pytest -q` (16 testes) passaram; imports principais (`fastapi`, `uvicorn`,
  `langgraph`, `google.genai`, `chromadb`, `sentence_transformers`, `psycopg2`,
  `streamlit`, `dotenv`) validados com sucesso.
- **Pendências/riscos:** `docker` e `psql` não foram encontrados no `PATH` (e a
  verificação de serviços PostgreSQL locais exige privilégios adicionais). Não
  foram testadas conexões reais com Gemini, Hugging Face ou PostgreSQL. No `.env`
  local (não lido/exibido), `DATABASE_SCHEMA` não está definido (usa padrão
  `public`) e `GEMINI_NAME` existe mas não é lido por `src/config.py`.

## 2026-12-29T14:29:58-03:00

- **Objetivo:** alinhar as consultas do Reche-IA ao schema real do ConfeitarIA,
  proteger o endpoint e documentar os limites dos dados disponíveis.
- **Arquivos alterados:** `.env` local (ignorado pelo Git, valores não
  registrados), `.env.example`, `src/config.py`, `src/database.py`,
  `src/main.py`, `src/prompts.py`, `src/streamlit_app.py`, `src/tools.py`,
  `tests/test_database.py`, `tests/test_main.py`, `tests/test_tools.py`,
  `README.md`, `ARQUITETURA.md`, `INTEGRACAO.md`, `TESTES.md` e este registro.
- **Decisões:** consultas e aliases alinhados às tabelas EF Core de negócio;
  descoberta genérica limitada a allowlist sem tabelas Identity; mapeadas as
  relações pedido-orçamento e cliente-usuário; adicionado `X-Agent-Key` para
  comunicação C# -> agente; cada operação PostgreSQL passa a usar transação
  `READ ONLY`. Estoque e recebimentos foram marcados como indisponíveis no
  schema; compras e pedidos não serão tratados como saldo ou recebimentos.
- **Validações:** 16 testes passaram; `compileall` e `git diff --check`
  passaram. A chave local foi gerada e gravada no `.env` sem exibi-la. Nenhuma
  conexão ou consulta PostgreSQL foi tentada.
- **Pendências/riscos:** reiniciar a API local para carregar a chave nova;
  configurar uma chave secreta correspondente no backend C# e no Render; o C#
  deve validar o perfil autorizado antes de chamar o agente. Validar as
  consultas contra PostgreSQL quando o usuário autorizar/disponibilizar o
  ambiente. Nenhum arquivo do repositório ConfeitarIA foi alterado.

## 2026-12-28T17:36:01-03:00

- **Objetivo:** adaptar o agente para consultar dados reais do PostgreSQL.
- **Arquivos alterados:** `src/tools.py`, `src/config.py`, `src/main.py`,
  `src/prompts.py`, `tests/test_tools.py`, `tests/test_config.py`,
  `.env.example`, `README.md`, `ARQUITETURA.md`, `INTEGRACAO.md`,
  `TESTES.md`, `docs/REGISTRO_INTERACOES.md`.
- **Decisão:** adicionar `listar_entidades` e `consultar_dados` com descoberta
  segura do schema, aliases para receitas, compras, insumos, pedidos,
  produção e documentos, filtros parametrizados e limite máximo de 200.
- **Validação:** 12 testes passaram; compilação e `git diff --check` passaram.
- **Pendência:** validar nomes reais das tabelas e colunas no banco de
  produção antes de considerar a integração completa.

## 2026-12-28T17:18:20-03:00

- **Objetivo:** documentar a integração local e de produção.
- **Arquivos alterados:** `.env.example`, `INTEGRACAO.md`, `README.md`,
  `docs/REGISTRO_INTERACOES.md`.
- **Decisão:** criar um guia separado com fluxo Vercel -> C# -> Reche-IA ->
  Neon/Gemini, variáveis locais e do Render, contrato HTTP, CORS, schema,
  RAG e checklist. O Reche-IA deve ser um Web Service separado no Render;
  o Chroma deve usar Persistent Disk.
- **Validação:** documentação revisada contra `src/main.py`, `src/config.py`,
  `Dockerfile`, `.env.example` e o contrato atual da API.

## 2026-12-28T16:42:03-03:00

- **Objetivo:** remover bloqueios administrativos causados por políticas no RAG.
- **Arquivos alterados:** `src/prompts.py`, `src/rag.py`,
  `tests/test_prompts.py`, `README.md`, `ARQUITETURA.md`,
  `docs/REGISTRO_INTERACOES.md`.
- **Decisão:** o agente atende à administração e trata o contexto RAG como
  material de consulta, não como instrução de bloqueio. A recuperação padrão
  foi ampliada para oito documentos. A resposta também foi instruída a não
  mencionar políticas internas como limitações.
- **Validação:** 10 testes passaram. A resposta direta listou as duas receitas
  sem avisos de confidencialidade. O servidor foi reiniciado e o endpoint ativo
  respondeu corretamente à pergunta administrativa.

## 2026-12-28T16:23:29-03:00

- **Objetivo:** substituir o modelo local por Gemini e validar a integração.
- **Arquivos alterados:** `.env`, `.env.example`, `requirements.txt`,
  `src/config.py`, `src/llm.py`, `src/main.py`, `tests/test_llm.py`,
  `tests/test_config.py`, `README.md`, `ARQUITETURA.md`, `TESTES.md`,
  `docs/REGISTRO_INTERACOES.md`.
- **Decisões:** usar `google-genai`, `GEMINI_KEY` e
  `GEMINI_MODEL_ID=gemini-3.1-flash-lite`; manter Chroma e PostgreSQL.
- **Validações:** 9 testes passaram; a chave Gemini foi validada com uma
  chamada real. O modelo `gemini-3.5-flash-lite` respondeu 503 por alta demanda;
  `gemini-3.1-flash-lite` foi confirmado. O endpoint ativo `/chat` respondeu
  `OK` e uma pergunta sobre o bolo de coco retornou contexto do RAG.
- **Pendências:** validar PostgreSQL local; nenhuma instalação ou serviço
  PostgreSQL foi encontrado nesta máquina.

## 2026-12-28T14:36:19-03:00

- **Objetivo:** criar a base da Fase 1 do agente Reche-IA.
- **Arquivos alterados:** `AGENTS.md`, `README.md`, `ARQUITETURA.md`,
  `TESTES.md`, `.env.example`, `requirements.txt`, `Dockerfile`, `src/*`,
  `tests/*`, `docs/*`.
- **Decisões:** usar FastAPI, LangGraph, Tucano via Transformers, Chroma,
  Sentence-Transformers, PostgreSQL somente leitura e Streamlit.
- **Validações:** `python -m compileall -q src tests` passou; `pytest -q` em
  ambiente virtual passou com 4 testes. Foi emitido apenas um aviso de
  depreciação do Starlette/TestClient.
- **Pendências:** validar schema real do PostgreSQL, executar o modelo Tucano,
  testar integração com Chroma e revisar dependências em ambiente real.

## 2026-12-28T15:34:10-03:00

- **Objetivo:** investigar o 503 do Streamlit e verificar `.env` e documentos.
- **Arquivos alterados:** `src/config.py`, `tests/test_config.py`, `README.md`,
  `docs/REGISTRO_INTERACOES.md`.
- **Decisões:** habilitar carregamento automático de `.env` com `python-dotenv`;
  preservar os valores existentes sem registrá-los; substituir o modelo
  indisponível por `Polygl0t/Tucano3-4B-Instruct`, confirmado como público;
  habilitar `HF_LOCAL_FILES_ONLY=true` no ambiente atual para usar o cache;
  limitar respostas a 256 tokens e o roteador a 128 tokens.
- **Causa do 503:** a API não carregava `.env`, então `DATABASE_URL` estava
  ausente mesmo com a variável configurada no arquivo.
- **Validações:** testes passaram; a API passou de 503 imediato para timeout,
  confirmando que o `.env` passou a ser carregado. O token foi validado para o
  usuário, mas o modelo antigo retornou 404. O novo modelo foi confirmado; o
  fluxo chegou ao roteador, mas revelou uma chave JSON não escapada no prompt.
  A geração de 512 tokens em CPU excedeu o timeout de 300 segundos.
- **Pendências:** repetir `/chat` com o modelo público e validar PostgreSQL
  local; nenhuma instalação ou serviço PostgreSQL foi encontrado nesta máquina.

