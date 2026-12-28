# Arquitetura do Reche-IA

## Objetivo

O Reche-IA é um microserviço Python que centraliza conversa em português,
consulta ao PostgreSQL e recuperação de documentos internos. A API é consumida
por um backend C# e pode ser testada por uma interface Streamlit.

## Componentes

| Componente | Responsabilidade |
| --- | --- |
| `src/main.py` | API FastAPI, validação de entrada e ciclo de vida |
| `src/agent.py` | Grafo LangGraph: recuperar, decidir, executar e responder |
| `src/llm.py` | Cliente Gemini via `google-genai` |
| `src/rag.py` | Embeddings, persistência Chroma e recuperação |
| `src/tools.py` | Registro e execução das ferramentas |
| `src/database.py` | Conexão PostgreSQL e validação de consultas somente leitura |
| `src/prompts.py` | Prompts de sistema, roteamento e resposta |
| `src/streamlit_app.py` | Cliente web de teste |

## Fluxo LangGraph

```text
entrada
  -> retrieve: busca contexto RAG
  -> route: modelo decide ferramenta ou resposta direta
  -> tool: executa ferramenta, se necessário
  -> answer: gera resposta final em português
  -> fim
```

O roteador retorna um JSON com `tool` e `arguments`. Uma ferramenta desconhecida
é tratada como erro explícito e a resposta final informa a falha.

## Contrato das ferramentas

| Ferramenta | Argumentos | Uso |
| --- | --- | --- |
| `consultar_pedidos` | `data_inicio`, `data_fim`, `cliente_id` | Pedidos por período ou cliente |
| `analisar_faturamento` | `periodo` | Soma e quantidade de pedidos válidos |
| `verificar_estoque` | `produto_id` | Quantidade atual |
| `buscar_cliente` | `nome`, `cliente_id` | Dados de cliente |
| `prever_demanda` | `produto_id`, `dias` | Média simples de 30 dias |
| `consultar_orcamentos` | `status`, `data_inicio` | Orçamentos por filtro |
| `listar_entidades` | Sem argumentos | Lista tabelas e colunas do schema |
| `consultar_dados` | `entidade`, `filtros`, `limite` | Consulta dados reais |

`periodo` aceita `hoje`, `7d`, `30d`, `mes`, `ano` ou
`AAAA-MM-DD:AAAA-MM-DD`.

## Contrato do banco

As ferramentas assumem tabelas e colunas mínimas:

- `pedidos`: `id`, `cliente_id`, `status`, `data_pedido`, `valor_total`.
- `estoque`: `produto_id`, `quantidade`, `unidade`, `atualizado_em`.
- `clientes`: `id`, `nome`, `telefone`, `email`, `ativo`.
- `itens_pedido`: `produto_id`, `data_pedido`, `quantidade`.
- `orcamentos`: `id`, `cliente_id`, `status`, `data_orcamento`, `valor_total`.

Antes de integrar ao banco real, valide nomes, tipos e índices. Se o schema
principal divergir, adapte somente `src/tools.py` e documente a decisão.

`consultar_dados` descobre tabelas no `DATABASE_SCHEMA`, encontra a entidade
por nome ou alias e usa parâmetros para filtros. Identificadores são validados
e somente consultas `SELECT` são permitidas.

## RAG

Documentos `.txt` e `.md` são indexados pela árvore `docs/`. A coleção Chroma é
persistida em `CHROMA_PERSIST_DIR`. Os embeddings usam
`EMBEDDING_MODEL_ID`. O contexto recuperado é incluído no prompt de resposta.
O agente atende à administração e usa documentos internos como dados de
consulta. Políticas internas presentes no RAG não podem bloquear a resposta
quando a pergunta pertence ao contexto administrativo.

## Segurança e operação

- `.env` nunca deve ser versionado.
- O banco recebe somente consultas `SELECT` ou `WITH`.
- Valores são enviados por parâmetros psycopg2.
- O endpoint não retorna credenciais ou prompts internos.
- O cliente Gemini é carregado sob demanda.
- `GEMINI_KEY` nunca deve ser registrada em logs ou documentação.
- O health check não depende de banco ou modelo.
- Logs não devem registrar tokens, senhas ou dados pessoais completos.

## Evoluções futuras

- Persistência de sessão e histórico por `session_id`.
- Autenticação da API e limites de taxa.
- Observabilidade com tracing e métricas.
- Validação do schema PostgreSQL na inicialização.
- Testes de integração com PostgreSQL e Chroma.
- Avaliação automática de respostas e roteamento.

