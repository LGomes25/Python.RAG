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
| `consultar_pedidos` | `data_inicio`, `data_fim`, `cliente_id` | Pedidos com status, entrega e itens detalhados |
| `analisar_faturamento` | `periodo` | Valores de pedidos entregues (não recebimentos) |
| `verificar_estoque` | `produto_id` | Informa que não há saldo de estoque no schema |
| `buscar_cliente` | `nome`, `cliente_id` | Dados de cliente |
| `prever_demanda` | `produto_id`, `dias` | Média simples de 30 dias |
| `consultar_orcamentos` | `status`, `data_inicio` | Orçamentos por filtro |
| `consultar_compras` | `insumo_id`, `data_inicio`, `data_fim` | Compras registradas |
| `analisar_compras` | `periodo` | Totais comprados por insumo |
| `listar_entidades` | Sem argumentos | Lista tabelas e colunas do schema |
| `consultar_dados` | `entidade`, `filtros`, `limite` | Consulta dados reais |

`periodo` aceita `hoje`, `7d`, `30d`, `mes`, `ano` ou
`AAAA-MM-DD:AAAA-MM-DD`.

## Contrato do banco

O contrato foi alinhado ao schema EF Core do ConfeitarIA:
`insumos`, `registros_compra`, `componentes`, `receitas_completas`,
`itens_receita`, `produtos`, `produto_componentes`, `itens_extras_produto`,
`precificacoes`, `historico_precificacao_produtos`, `clientes_orcamento`,
`orcamentos`, `itens_orcamento` e `pedidos`.

Entidades de orçamento/pedido usam colunas PostgreSQL quoted PascalCase (por
exemplo, `"DataCriacao"` e `"StatusProducao"`); insumos e compras usam
snake_case. Consultas administrativas fixas respeitam essa diferença.
Descoberta e consulta genérica são limitadas à lista explícita de negócio;
tabelas Identity, tokens, códigos de verificação e endereços ficam excluídos.

Não há tabela de saldo/movimentação de estoque nem tabela de recebimentos.
Compras não equivalem a saldo e valores de pedidos entregues não comprovam
recebimento. A previsão de demanda é uma estimativa baseada em itens de
orçamentos aprovados. A consulta consolidada de pedidos foi validada contra o
PostgreSQL local; os testes unitários cobrem mapeamentos e filtros.

`consultar_dados` descobre tabelas no `DATABASE_SCHEMA`, encontra a entidade
por nome ou alias e usa parâmetros para filtros. Identificadores são validados
e somente consultas `SELECT` são permitidas.

`consultar_pedidos` une pedidos e orçamentos aos itens de orçamento, retornando
data/hora de entrega e quantidades com nomes de produtos, receitas, componentes
ou insumos. A consulta permanece limitada a dados de negócio e somente leitura.

## RAG

Documentos `.txt` e `.md` são indexados pela árvore `docs/`. A coleção Chroma é
persistida em `CHROMA_PERSIST_DIR`. Os embeddings usam
`EMBEDDING_MODEL_ID`. O contexto recuperado é incluído no prompt de resposta.
O agente atende à administração e usa documentos internos como dados de
consulta. Políticas internas presentes no RAG não podem bloquear a resposta
quando a pergunta pertence ao contexto administrativo.

## Segurança e operação

- `.env` nunca deve ser versionado.
- O banco recebe somente consultas `SELECT` ou `WITH`, dentro de transação
  `READ ONLY`; prefira também uma credencial PostgreSQL apenas com `SELECT`.
- Valores são enviados por parâmetros psycopg2.
- O endpoint não retorna credenciais ou prompts internos.
- O cliente Gemini é carregado sob demanda.
- Chamadas HTTP ao Gemini têm timeout configurável (`GEMINI_HTTP_TIMEOUT_MS`,
  padrão de 30 segundos) e até duas tentativas para falhas transitórias, para
  limitar a duração de indisponibilidades do provedor.
- `GEMINI_KEY` nunca deve ser registrada em logs ou documentação.
- O health check não depende de banco ou modelo.
- Logs não devem registrar tokens, senhas ou dados pessoais completos.

## Evoluções futuras

- Persistência de sessão e histórico por `session_id`.
- Rotação periódica da chave de serviço e limites de taxa.
- Observabilidade com tracing e métricas.
- Validação do schema PostgreSQL na inicialização.
- Testes de integração com PostgreSQL e Chroma.
- Avaliação automática de respostas e roteamento.

