# Estratégia de testes

## Comandos

```powershell
pytest -q
python -m compileall -q src tests
```

O teste de health não carrega modelo nem banco. Testes de integração com
Gemini, PostgreSQL e Chroma devem ser separados e executados apenas com
credenciais e recursos locais disponíveis.

## Cobertura atual

| Arquivo | Cenário |
| --- | --- |
| `tests/test_tools.py` | Parametrização de pedidos e erro de ferramenta |
| `tests/test_agent.py` | Resposta direta sem chamada de ferramenta |
| `tests/test_main.py` | Health sem banco ou modelo |
| `tests/test_tools.py` | Consultas fixas, descoberta e filtros genéricos |
| `tests/test_config.py` | `.env`, Gemini e `DATABASE_SCHEMA` |
| `tests/test_llm.py` | Geração Gemini, configuração e JSON do roteador |
| `tests/test_config.py` | Carregamento de `.env` e configuração Gemini |

## Critérios de aceite da Fase 1

- API inicia com `GET /health`.
- `/chat` valida mensagem vazia pelo schema.
- O grafo possui etapas de recuperação, roteamento, ferramenta e resposta.
- Consultas SQL são somente leitura e usam parâmetros.
- O RAG indexa `.txt` e `.md` e retorna contexto vazio quando a coleção está vazia.
- A interface Streamlit chama `POST /chat`.
- A documentação contém configuração, arquitetura e execução.

## Testes de integração pendentes

1. Inicializar PostgreSQL com schema de teste.
2. Executar todas as ferramentas e comparar resultados.
3. Validar a chave Gemini e o modelo configurado.
4. Conectar ao schema real e validar `listar_entidades`.
5. Executar `consultar_dados` para receitas, compras, insumos e pedidos.
6. Indexar documentos reais e validar recuperação por similaridade.
7. Executar a API via Docker e testar CORS.

