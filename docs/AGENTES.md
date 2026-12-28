# Agentes e responsabilidades

Este projeto usa um agente principal e papéis de desenvolvimento. Os papéis
não são processos autônomos separados; são responsabilidades normativas para
quem implementa ou revisa o projeto.

## Agente principal Reche-IA

- Recupera contexto RAG.
- Decide se uma ferramenta é necessária.
- Executa a ferramenta correta.
- Gera resposta final em português brasileiro.
- Não inventa dados nem revela credenciais.

## Papéis de desenvolvimento

| Papel | Responsabilidade | Artefatos principais |
| --- | --- | --- |
| Arquitetura | Definir fluxo, contratos e limites | `ARQUITETURA.md` |
| Implementação | Manter módulos Python e API | `src/` |
| Dados | Validar schema e consultas SQL | `src/database.py`, `src/tools.py` |
| RAG | Organizar documentos e embeddings | `docs/`, `src/rag.py` |
| Qualidade | Criar testes e validar comportamento | `tests/`, `TESTES.md` |
| Documentação | Atualizar README e registros | `README.md`, `docs/` |

## Regras de colaboração

- Uma alteração deve ser registrada em `docs/REGISTRO_INTERACOES.md`.
- Decisões que alterem arquitetura devem ser refletidas em `ARQUITETURA.md`.
- Testes novos devem cobrir comportamento, não constantes triviais.
- Dependências e variáveis novas devem ser documentadas em
  `requirements.txt` e `.env.example`.

