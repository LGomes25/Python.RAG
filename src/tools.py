"""Ferramentas de consulta usadas pelo agente."""

from collections.abc import Callable, Sequence
from datetime import date, timedelta
import re
import unicodedata
from typing import Any

from .database import PostgresDatabase


class ToolError(RuntimeError):
    """Erro ao executar uma ferramenta."""


class ToolRegistry:
    def __init__(
        self,
        database: PostgresDatabase,
        schema: str = "public",
    ) -> None:
        self._database = database
        self._schema = _validate_identifier(schema, "schema")
        self._tools: dict[str, Callable[..., Any]] = {
            "consultar_pedidos": self.consultar_pedidos,
            "analisar_faturamento": self.analisar_faturamento,
            "verificar_estoque": self.verificar_estoque,
            "buscar_cliente": self.buscar_cliente,
            "prever_demanda": self.prever_demanda,
            "consultar_orcamentos": self.consultar_orcamentos,
            "listar_entidades": self.listar_entidades,
            "consultar_dados": self.consultar_dados,
        }

    def execute(self, name: str, arguments: dict[str, Any]) -> Any:
        tool = self._tools.get(name)
        if tool is None:
            raise ToolError(f"Ferramenta desconhecida: {name}")
        try:
            return tool(**arguments)
        except TypeError as exc:
            raise ToolError(f"Argumentos inválidos para {name}: {exc}") from exc

    def consultar_pedidos(
        self,
        data_inicio: str | None = None,
        data_fim: str | None = None,
        cliente_id: int | None = None,
    ) -> list[dict[str, Any]]:
        query = """
            SELECT p.id, p.cliente_id, p.status, p.data_pedido, p.valor_total
            FROM pedidos p
            WHERE (%s::date IS NULL OR p.data_pedido >= %s::date)
              AND (%s::date IS NULL OR p.data_pedido <= %s::date)
              AND (%s::integer IS NULL OR p.cliente_id = %s::integer)
            ORDER BY p.data_pedido DESC
        """
        parameters: Sequence[Any] = (
            data_inicio,
            data_inicio,
            data_fim,
            data_fim,
            cliente_id,
            cliente_id,
        )
        return self._database.execute_query(query, parameters)

    def analisar_faturamento(self, periodo: str) -> list[dict[str, Any]]:
        start, end = _resolve_period(periodo)
        query = """
            SELECT COALESCE(SUM(valor_total), 0) AS faturamento,
                   COUNT(*) AS quantidade_pedidos
            FROM pedidos
            WHERE data_pedido BETWEEN %s::date AND %s::date
              AND status NOT IN ('cancelado', 'cancelada')
        """
        return self._database.execute_query(query, (start, end))

    def verificar_estoque(self, produto_id: int) -> list[dict[str, Any]]:
        query = """
            SELECT produto_id, quantidade, unidade, atualizado_em
            FROM estoque
            WHERE produto_id = %s::integer
        """
        return self._database.execute_query(query, (produto_id,))

    def buscar_cliente(
        self, nome: str | None = None, cliente_id: int | None = None
    ) -> list[dict[str, Any]]:
        query = """
            SELECT id, nome, telefone, email, ativo
            FROM clientes
            WHERE (%s::integer IS NULL OR id = %s::integer)
              AND (%s::text IS NULL OR nome ILIKE '%' || %s::text || '%')
            ORDER BY nome
        """
        parameters = (cliente_id, cliente_id, nome, nome)
        return self._database.execute_query(query, parameters)

    def prever_demanda(self, produto_id: int, dias: int = 7) -> list[dict[str, Any]]:
        if dias < 1:
            raise ToolError("dias deve ser maior ou igual a 1.")
        query = """
            SELECT DATE_TRUNC('day', data_pedido)::date AS dia,
                   SUM(quantidade) AS quantidade
            FROM itens_pedido
            WHERE produto_id = %s::integer
              AND data_pedido >= CURRENT_DATE - INTERVAL '30 days'
            GROUP BY 1
            ORDER BY 1
        """
        history = self._database.execute_query(query, (produto_id,))
        average = (
            sum(float(row["quantidade"]) for row in history) / len(history)
            if history
            else 0.0
        )
        return [
            {
                "produto_id": produto_id,
                "dias": dias,
                "media_diaria_30_dias": average,
                "previsao": average * dias,
                "observacao": "Estimativa simples; valide com sazonalidade e estoque.",
            }
        ]

    def consultar_orcamentos(
        self, status: str | None = None, data_inicio: str | None = None
    ) -> list[dict[str, Any]]:
        query = """
            SELECT id, cliente_id, status, data_orcamento, valor_total
            FROM orcamentos
            WHERE (%s::text IS NULL OR status = %s::text)
              AND (%s::date IS NULL OR data_orcamento >= %s::date)
            ORDER BY data_orcamento DESC
        """
        parameters = (status, status, data_inicio, data_inicio)
        return self._database.execute_query(query, parameters)

    def listar_entidades(self) -> list[dict[str, Any]]:
        metadata = self._get_metadata()
        return _group_metadata(metadata)

    def consultar_dados(
        self,
        entidade: str,
        filtros: dict[str, Any] | None = None,
        limite: int = 50,
    ) -> dict[str, Any]:
        if not entidade.strip():
            raise ToolError("entidade deve ser informada.")
        if limite < 1 or limite > 200:
            raise ToolError("limite deve estar entre 1 e 200.")
        if filtros is not None and not isinstance(filtros, dict):
            raise ToolError("filtros deve ser um objeto.")

        metadata = self._get_metadata()
        table_name = _find_table(entidade, metadata)
        if table_name is None:
            return {
                "status": "sem_correspondencia",
                "entidade_consultada": entidade,
                "entidades_disponiveis": _group_metadata(metadata),
            }

        _validate_identifier(table_name, "tabela")
        columns = [
            row["column_name"]
            for row in metadata
            if row["table_name"] == table_name
        ]
        where_parts: list[str] = []
        parameters: list[Any] = []
        for column, value in (filtros or {}).items():
            if column not in columns:
                raise ToolError(
                    f"Coluna '{column}' não existe em '{table_name}'."
                )
            quoted_column = _quote_identifier(column)
            if isinstance(value, str):
                where_parts.append(f"{quoted_column}::text ILIKE %s")
                parameters.append(f"%{value}%")
            else:
                where_parts.append(f"{quoted_column} = %s")
                parameters.append(value)

        query = f"SELECT * FROM {_quote_identifier(self._schema)}.{_quote_identifier(table_name)}"
        if where_parts:
            query += " WHERE " + " AND ".join(where_parts)
        query += " LIMIT %s"
        parameters.append(limite)
        rows = self._database.execute_query(query, parameters)
        return {
            "status": "ok",
            "tabela": table_name,
            "colunas": columns,
            "quantidade": len(rows),
            "dados": rows,
        }

    def _get_metadata(self) -> list[dict[str, Any]]:
        query = """
            SELECT table_name, column_name, data_type
            FROM information_schema.columns
            WHERE table_schema = %s
            ORDER BY table_name, ordinal_position
        """
        return self._database.execute_query(query, (self._schema,))


def _resolve_period(periodo: str) -> tuple[date, date]:
    today = date.today()
    normalized = periodo.lower().strip()
    if normalized == "hoje":
        return today, today
    if normalized == "7d":
        return today - timedelta(days=6), today
    if normalized == "30d":
        return today - timedelta(days=29), today
    if normalized == "mes":
        return today.replace(day=1), today
    if normalized == "ano":
        return today.replace(month=1, day=1), today
    try:
        start, end = normalized.split(":", 1)
        return date.fromisoformat(start), date.fromisoformat(end)
    except ValueError as exc:
        raise ToolError(
            "Período inválido. Use hoje, 7d, 30d, mes, ano ou AAAA-MM-DD:AAAA-MM-DD."
        ) from exc


def _normalize(value: str) -> str:
    decomposed = unicodedata.normalize("NFKD", value)
    ascii_value = decomposed.encode("ascii", "ignore").decode("ascii")
    return re.sub(r"[^a-z0-9]+", "_", ascii_value.lower()).strip("_")


def _validate_identifier(value: str, label: str) -> str:
    if not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_$]*", value):
        raise ToolError(f"{label} inválido.")
    return value


def _quote_identifier(value: str) -> str:
    _validate_identifier(value, "identificador")
    return f'"{value}"'


def _find_table(
    entity: str,
    metadata: list[dict[str, Any]],
) -> str | None:
    normalized_entity = _normalize(entity)
    aliases = {
        "receita": ("receita", "receitas", "ficha", "fichas"),
        "compras": ("compra", "compras", "pedido_compra"),
        "insumos": ("insumo", "insumos", "materia_prima", "materias_primas"),
        "pedidos": ("pedido", "pedidos"),
        "estoque": ("estoque", "itens_estoque"),
        "clientes": ("cliente", "clientes"),
        "orcamentos": ("orcamento", "orcamentos"),
        "producao": ("producao", "ordem_producao"),
        "documentos": ("documento", "documentos", "manual", "politica"),
        "documentacao": ("documento", "documentos", "manual", "politica"),
    }
    candidates = aliases.get(normalized_entity, (normalized_entity,))
    table_names = sorted({row["table_name"] for row in metadata})

    for candidate in candidates:
        normalized_candidate = _normalize(candidate)
        for table_name in table_names:
            normalized_table = _normalize(table_name)
            if normalized_table == normalized_candidate:
                return table_name
    for candidate in candidates:
        normalized_candidate = _normalize(candidate)
        for table_name in table_names:
            normalized_table = _normalize(table_name)
            if normalized_candidate in normalized_table:
                return table_name
    return None


def _group_metadata(metadata: list[dict[str, Any]]) -> list[dict[str, Any]]:
    grouped: dict[str, list[dict[str, str]]] = {}
    for row in metadata:
        grouped.setdefault(row["table_name"], []).append(
            {
                "coluna": row["column_name"],
                "tipo": row["data_type"],
            }
        )
    return [
        {"tabela": table_name, "colunas": columns}
        for table_name, columns in sorted(grouped.items())
    ]

