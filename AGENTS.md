# Instruções normativas para agentes

Este arquivo define o comportamento obrigatório de qualquer agente que altere este
repositório. Ele é a fonte de verdade para desenvolvimento, documentação e registro.

## Obrigatoriedades

1. Antes de alterar o projeto, leia `README.md`, `ARQUITETURA.md` e
   `docs/REGISTRO_INTERACOES.md`.
2. Faça mudanças cirúrgicas, preserve alterações locais não relacionadas e não
   exponha credenciais.
3. Atualize a documentação diretamente relacionada a qualquer mudança.
4. Ao concluir uma interação, registre em `docs/REGISTRO_INTERACOES.md`:
   - data/hora;
   - objetivo;
   - arquivos alterados;
   - decisões;
   - validações executadas;
   - pendências ou riscos.
5. Ao identificar um padrão reutilizável ou uma falha recorrente, atualize
   `docs/AGENTES.md` ou `ARQUITETURA.md`.
6. Não faça commit nem push sem solicitação explícita do usuário.
7. Não altere `.env`; use `.env.example` para documentar novas variáveis.
8. Valide a menor superfície possível antes de concluir. Quando a validação
   exigir dependências ainda não instaladas, registre isso como pendência.

## Ordem de trabalho

1. Inspecionar o estado atual e identificar arquivos relevantes.
2. Planejar a mudança e perguntar apenas quando houver decisão que altere
   comportamento ou escopo.
3. Implementar e atualizar documentação.
4. Executar testes, compilação ou validação equivalente.
5. Registrar a interação e informar resultados, riscos e próximos passos.

## Padrões de código

- Python 3.11+, tipagem explícita e funções pequenas.
- Imports pesados devem ser carregados dentro da função que os usa.
- Consultas SQL devem usar parâmetros, nunca interpolação de valores.
- Respostas ao usuário devem ser em português brasileiro.
- Erros devem ser explícitos; não usar fallback que esconda falha.

