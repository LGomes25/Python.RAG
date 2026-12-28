"""Fluxo LangGraph do agente Reche-IA."""

from typing import Any, TypedDict

from .llm import LLMClient
from .prompts import ANSWER_PROMPT, SYSTEM_PROMPT
from .rag import RAGStore
from .tools import ToolRegistry


class AgentState(TypedDict, total=False):
    question: str
    rag_context: str
    tool_name: str | None
    tool_arguments: dict[str, Any]
    tool_result: Any
    response: str
    error: str | None


class RecheIAAgent:
    def __init__(
        self,
        llm: LLMClient,
        rag: RAGStore,
        tools: ToolRegistry,
    ) -> None:
        self.llm = llm
        self.rag = rag
        self.tools = tools
        self._graph: Any | None = None

    def _retrieve(self, state: AgentState) -> AgentState:
        context = self.rag.retrieve(state["question"])
        return {"rag_context": context}

    def _route(self, state: AgentState) -> AgentState:
        plan = self.llm.plan(state["question"], state.get("rag_context", ""))
        return {
            "tool_name": plan.get("tool"),
            "tool_arguments": plan.get("arguments", {}),
        }

    def _should_use_tool(self, state: AgentState) -> str:
        return "tool" if state.get("tool_name") else "answer"

    def _execute_tool(self, state: AgentState) -> AgentState:
        tool_name = state.get("tool_name")
        if not tool_name:
            return {"error": "Plano sem ferramenta."}
        try:
            result = self.tools.execute(
                tool_name, state.get("tool_arguments", {})
            )
            return {"tool_result": result}
        except Exception as exc:
            return {"error": str(exc)}

    def _answer(self, state: AgentState) -> AgentState:
        prompt = ANSWER_PROMPT.format(
            system_prompt=SYSTEM_PROMPT,
            rag_context=state.get("rag_context", "") or "Nenhum contexto recuperado.",
            tool_result=state.get("tool_result", "Nenhuma ferramenta usada."),
            question=state["question"],
        )
        if state.get("error"):
            prompt += f"\nErro de execução: {state['error']}"
        return {"response": self.llm.generate(prompt)}

    def _build_graph(self) -> Any:
        try:
            from langgraph.graph import END, StateGraph
        except ImportError as exc:
            raise RuntimeError("Dependência langgraph não instalada.") from exc

        graph = StateGraph(AgentState)
        graph.add_node("retrieve", self._retrieve)
        graph.add_node("route", self._route)
        graph.add_node("tool", self._execute_tool)
        graph.add_node("answer", self._answer)
        graph.set_entry_point("retrieve")
        graph.add_edge("retrieve", "route")
        graph.add_conditional_edges(
            "route",
            self._should_use_tool,
            {"tool": "tool", "answer": "answer"},
        )
        graph.add_edge("tool", "answer")
        graph.add_edge("answer", END)
        return graph.compile()

    def invoke(self, question: str) -> dict[str, Any]:
        if not question.strip():
            raise ValueError("A pergunta não pode estar vazia.")
        if self._graph is None:
            self._graph = self._build_graph()
        return self._graph.invoke({"question": question})

