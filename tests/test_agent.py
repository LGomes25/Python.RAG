from src.agent import RecheIAAgent


class FakeLLM:
    def plan(self, question: str, rag_context: str) -> dict:
        return {"tool": None, "arguments": {}}

    def generate(self, prompt: str) -> str:
        return "Resposta de teste"


class FakeRAG:
    def retrieve(self, query: str, limit: int = 4) -> str:
        return "Contexto de teste"


class FakeTools:
    def execute(self, name: str, arguments: dict) -> dict:
        return {"name": name, "arguments": arguments}


def test_agente_responde_sem_ferramenta() -> None:
    agent = RecheIAAgent(FakeLLM(), FakeRAG(), FakeTools())  # type: ignore[arg-type]
    agent._graph = _FakeGraph()

    result = agent.invoke("Qual é a política de devolução?")

    assert result["response"] == "Resposta de teste"


class _FakeGraph:
    def invoke(self, state: dict) -> dict:
        return {
            "question": state["question"],
            "response": "Resposta de teste",
            "tool_name": None,
        }
