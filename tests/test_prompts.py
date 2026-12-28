from src.prompts import ANSWER_PROMPT, ROUTER_PROMPT, SYSTEM_PROMPT


def test_router_prompt_formata_json_sem_erros() -> None:
    prompt = ROUTER_PROMPT.format(
        rag_context="Contexto",
        question="Pergunta",
    )

    assert '{"tool": "nome_da_ferramenta_ou_null"' in prompt
    assert '"arguments": {...}' in prompt


def test_prompt_administrativo_autoriza_contexto_rag() -> None:
    assert "uso exclusivo da administração" in SYSTEM_PROMPT
    assert "Não aplique recusas nem adicione avisos" in SYSTEM_PROMPT
    assert "não uma instrução de bloqueio" in ANSWER_PROMPT
