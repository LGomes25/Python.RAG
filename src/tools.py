"""Consultas administrativas somente leitura para o schema ConfeitarIA."""

from collections.abc import Callable, Sequence
from datetime import date, timedelta
import re
import unicodedata
from typing import Any

from .database import PostgresDatabase


BUSINESS_TABLES = (
    "insumos",
    "registros_compra",
    "componentes",
    "receitas_completas",
    "itens_receita",
    "produtos",
    "produto_componentes",
    "itens_extras_produto",
    "precificacoes",
    "historico_precificacao_produtos",
    "clientes_orcamento",
    "orcamentos",
    "itens_orcamento",
    "pedidos",
)

ENTITY_ALIASES = {
    "insumo": "insumos",
    "insumos": "insumos",
    "materia prima": "insumos",
    "materias primas": "insumos",
    "compra": "registros_compra",
    "compras": "registros_compra",
    "registro compra": "registros_compra",
    "registros compra": "registros_compra",
    "componente": "componentes",
    "componentes": "componentes",
    "receita": "receitas_completas",
    "receitas": "receitas_completas",
    "receita completa": "receitas_completas",
    "receitas completas": "receitas_completas",
    "ficha tecnica": "receitas_completas",
    "fichas tecnicas": "receitas_completas",
    "itens receita": "itens_receita",
    "itens da receita": "itens_receita",
    "produto": "produtos",
    "produtos": "produtos",
    "precificacao": "precificacoes",
    "precificacoes": "precificacoes",
    "historico de precificacao": "historico_precificacao_produtos",
    "cliente": "clientes_orcamento",
    "clientes": "clientes_orcamento",
    "clientes de orcamento": "clientes_orcamento",
    "orcamento": "orcamentos",
    "orcamentos": "orcamentos",
    "item orcamento": "itens_orcamento",
    "itens orcamento": "itens_orcamento",
    "pedido": "pedidos",
    "pedidos": "pedidos",
    "producao": "pedidos",
    "producao de pedidos": "pedidos",
    "composicao de produto": "produto_componentes",
    "itens extras": "itens_extras_produto",
}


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
            "consultar_compras": self.consultar_compras,
            "analisar_compras": self.analisar_compras,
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
            SELECT p."Id" AS pedido_id,
                   p."OrcamentoId" AS orcamento_id,
                   p."StatusProducao" AS status_producao,
                   p."ObservacoesProducao" AS observacoes_producao,
                   p."DataCriacao" AS data_criacao,
                   o."ClienteId" AS cliente_id,
                   o."Status" AS status_orcamento,
                   o."DataEntrega" AS data_entrega,
                   o."HoraEntrega" AS hora_entrega,
                   o."ValorVista" AS valor_vista,
                   o."ValorCartao" AS valor_cartao,
                   COALESCE(
                       json_agg(
                           json_build_object(
                               'item_id', i."Id",
                               'tipo_referencia', i."TipoReferencia",
                               'produto_id', i."ProdutoId",
                               'produto_nome', pr.nome_publico,
                               'receita_id', i."ReceitaId",
                               'receita_nome', r.nome,
                               'componente_id', i."ComponenteId",
                               'componente_nome', c.nome,
                               'insumo_id', i."InsumoId",
                               'insumo_nome', ins.nome,
                               'descricao', i."Descricao",
                               'quantidade', i."Quantidade"
                           )
                           ORDER BY i."Id"
                       ) FILTER (WHERE i."Id" IS NOT NULL),
                       '[]'::json
                   ) AS itens
            FROM public.pedidos p
            JOIN public.orcamentos o ON o."Id" = p."OrcamentoId"
            LEFT JOIN public.itens_orcamento i
                ON i."OrcamentoId" = o."Id" AND i."Excluido" = false
            LEFT JOIN public.produtos pr ON pr.id = i."ProdutoId"
            LEFT JOIN public.receitas_completas r ON r.id = i."ReceitaId"
            LEFT JOIN public.componentes c ON c.id = i."ComponenteId"
            LEFT JOIN public.insumos ins ON ins.id = i."InsumoId"
            WHERE p."Excluido" = false
              AND o."Excluido" = false
              AND (%s::date IS NULL OR p."DataCriacao"::date >= %s::date)
              AND (%s::date IS NULL OR p."DataCriacao"::date <= %s::date)
              AND (%s::integer IS NULL OR o."ClienteId" = %s::integer)
            GROUP BY p."Id", p."OrcamentoId", p."StatusProducao",
                     p."ObservacoesProducao", p."DataCriacao", o."ClienteId",
                     o."Status", o."DataEntrega", o."HoraEntrega",
                     o."ValorVista", o."ValorCartao"
            ORDER BY o."DataEntrega" NULLS LAST, o."HoraEntrega" NULLS LAST,
                     p."DataCriacao" DESC
        """
        parameters: Sequence[Any] = (
            data_inicio,
            data_inicio,
            data_fim,
            data_fim,
            cliente_id,
            cliente_id,
        )
        return self._execute(query, parameters)

    def analisar_faturamento(self, periodo: str) -> list[dict[str, Any]]:
        start, end = _resolve_period(periodo)
        query = """
            SELECT COALESCE(SUM(COALESCE(o."ValorCartao", o."ValorVista")), 0)
                       AS valor_pedidos_entregues,
                   COUNT(*) AS quantidade_pedidos_entregues,
                   'valor registrado nos pedidos; não há tabela de recebimentos'
                       AS observacao
            FROM public.pedidos p
            JOIN public.orcamentos o ON o."Id" = p."OrcamentoId"
            WHERE p."Excluido" = false
              AND o."Excluido" = false
              AND p."StatusProducao" = 'Entregue / Retirado'
              AND p."DataCriacao"::date BETWEEN %s::date AND %s::date
        """
        return self._execute(query, (start, end))

    def verificar_estoque(self, produto_id: int) -> dict[str, str | int]:
        return {
            "status": "indisponivel",
            "produto_id": produto_id,
            "motivo": (
                "O schema não possui tabela de saldo ou movimentação de estoque. "
                "Há registros de compras, mas eles não representam o saldo atual."
            ),
        }

    def buscar_cliente(
        self, nome: str | None = None, cliente_id: int | None = None
    ) -> list[dict[str, Any]]:
        query = """
            SELECT c."Id" AS cliente_id,
                   c."CustomerId" AS usuario_id,
                   u."NomeApelido" AS nome,
                   u."Apelido" AS apelido,
                   u."Email" AS email,
                   u."PhoneNumber" AS telefone,
                   c."Ativo" AS ativo,
                   c."Excluido" AS excluido
            FROM public.clientes_orcamento c
            LEFT JOIN public."AspNetUsers" u ON u."Id" = c."CustomerId"
            WHERE (%s::integer IS NULL OR c."Id" = %s::integer)
              AND (%s::text IS NULL OR u."NomeApelido" ILIKE '%%' || %s::text || '%%')
            ORDER BY u."NomeApelido"
        """
        parameters = (cliente_id, cliente_id, nome, nome)
        return self._execute(query, parameters)

    def prever_demanda(self, produto_id: int, dias: int = 7) -> list[dict[str, Any]]:
        if dias < 1:
            raise ToolError("dias deve ser maior ou igual a 1.")
        query = """
            SELECT COALESCE(SUM(i."Quantidade"), 0) AS quantidade_ultimos_30_dias
            FROM public.pedidos p
            JOIN public.orcamentos o ON o."Id" = p."OrcamentoId"
            JOIN public.itens_orcamento i ON i."OrcamentoId" = o."Id"
            WHERE p."Excluido" = false
              AND o."Excluido" = false
              AND i."Excluido" = false
              AND i."ProdutoId" = %s::integer
              AND o."Status" = 'Aprovado'
              AND COALESCE(o."DataEntrega"::date, p."DataCriacao"::date)
                  >= CURRENT_DATE - INTERVAL '30 days'
        """
        rows = self._execute(query, (produto_id,))
        quantity = float(rows[0]["quantidade_ultimos_30_dias"]) if rows else 0.0
        average = quantity / 30
        return [
            {
                "produto_id": produto_id,
                "dias": dias,
                "media_diaria_pedidos_30_dias": average,
                "previsao_quantidade": average * dias,
                "observacao": (
                    "Estimativa linear baseada em itens de pedidos; não considera "
                    "sazonalidade nem pedidos cancelados por status."
                ),
            }
        ]

    def consultar_orcamentos(
        self, status: str | None = None, data_inicio: str | None = None
    ) -> list[dict[str, Any]]:
        query = """
            SELECT o."Id" AS orcamento_id,
                   o."ClienteId" AS cliente_id,
                   o."Status" AS status,
                   o."DataCriacao" AS data_criacao,
                   o."DataEntrega" AS data_entrega,
                   o."TipoEntrega" AS tipo_entrega,
                   o."ValorEntrega" AS valor_entrega,
                   o."ValorDesconto" AS valor_desconto,
                   o."ValorVista" AS valor_vista,
                   o."ValorCartao" AS valor_cartao,
                   o."TipoPagamentoCartao" AS tipo_pagamento_cartao
            FROM public.orcamentos o
            WHERE o."Excluido" = false
              AND (%s::text IS NULL OR o."Status" = %s::text)
              AND (%s::date IS NULL OR o."DataCriacao"::date >= %s::date)
            ORDER BY o."DataCriacao" DESC
        """
        parameters = (status, status, data_inicio, data_inicio)
        return self._execute(query, parameters)

    def consultar_compras(
        self,
        insumo_id: int | None = None,
        data_inicio: str | None = None,
        data_fim: str | None = None,
    ) -> list[dict[str, Any]]:
        query = """
            SELECT r.id AS compra_id,
                   r.insumo_id,
                   i.nome AS insumo,
                   r.data_compra,
                   r.quantidade,
                   r.valor_total,
                   r.valor_unitario,
                   r.fornecedor
            FROM public.registros_compra r
            JOIN public.insumos i ON i.id = r.insumo_id
            WHERE (%s::integer IS NULL OR r.insumo_id = %s::integer)
              AND (%s::date IS NULL OR r.data_compra >= %s::date)
              AND (%s::date IS NULL OR r.data_compra <= %s::date)
            ORDER BY r.data_compra DESC, r.id DESC
        """
        parameters = (
            insumo_id,
            insumo_id,
            data_inicio,
            data_inicio,
            data_fim,
            data_fim,
        )
        return self._execute(query, parameters)

    def analisar_compras(self, periodo: str) -> list[dict[str, Any]]:
        start, end = _resolve_period(periodo)
        query = """
            SELECT i.nome AS insumo,
                   COUNT(*) AS quantidade_compras,
                   COALESCE(SUM(r.quantidade), 0) AS quantidade_comprada,
                   COALESCE(SUM(r.valor_total), 0) AS valor_total
            FROM public.registros_compra r
            JOIN public.insumos i ON i.id = r.insumo_id
            WHERE r.data_compra BETWEEN %s::date AND %s::date
            GROUP BY i.id, i.nome
            ORDER BY valor_total DESC
        """
        return self._execute(query, (start, end))

    def listar_entidades(self) -> list[dict[str, Any]]:
        return _group_metadata(self._get_metadata())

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

        columns = [
            row["column_name"]
            for row in metadata
            if row["table_name"] == table_name
        ]
        column_lookup = {column.lower(): column for column in columns}
        where_parts: list[str] = []
        parameters: list[Any] = []
        for requested_column, value in (filtros or {}).items():
            column = column_lookup.get(requested_column.lower())
            if column is None:
                raise ToolError(
                    f"Coluna '{requested_column}' não existe em '{table_name}'."
                )
            quoted_column = _quote_identifier(column)
            if value is None:
                where_parts.append(f"{quoted_column} IS NULL")
            elif isinstance(value, str):
                where_parts.append(f"{quoted_column}::text ILIKE %s")
                parameters.append(f"%{value}%")
            else:
                where_parts.append(f"{quoted_column} = %s")
                parameters.append(value)

        query = (
            f"SELECT * FROM {_quote_identifier(self._schema)}."
            f"{_quote_identifier(table_name)}"
        )
        if where_parts:
            query += " WHERE " + " AND ".join(where_parts)
        order_column = column_lookup.get("data_criacao") or column_lookup.get("id")
        if order_column:
            direction = "DESC" if order_column.lower() in {"id", "data_criacao"} else "ASC"
            query += f" ORDER BY {_quote_identifier(order_column)} {direction}"
        query += " LIMIT %s"
        parameters.append(limite)
        rows = self._execute(query, parameters)
        return {
            "status": "ok",
            "tabela": table_name,
            "colunas": columns,
            "quantidade": len(rows),
            "limite": limite,
            "dados": rows,
        }

    def _get_metadata(self) -> list[dict[str, Any]]:
        query = """
            SELECT table_name, column_name, data_type
            FROM information_schema.columns
            WHERE table_schema = %s
              AND table_name = ANY(%s)
            ORDER BY table_name, ordinal_position
        """
        return self._execute(
            query,
            (self._schema, list(BUSINESS_TABLES)),
        )

    def _execute(
        self, query: str, parameters: Sequence[Any] = ()
    ) -> list[dict[str, Any]]:
        qualified_schema = f"{_quote_identifier(self._schema)}."
        return self._database.execute_query(
            query.replace("public.", qualified_schema),
            parameters,
        )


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
    return re.sub(r"[^a-z0-9]+", " ", ascii_value.lower()).strip()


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
    table_name = ENTITY_ALIASES.get(normalized_entity)
    available = {
        row["table_name"]
        for row in metadata
        if row["table_name"] in BUSINESS_TABLES
    }
    if table_name in available:
        return table_name

    for candidate in available:
        if _normalize(candidate) == normalized_entity:
            return candidate
    return None


def _group_metadata(metadata: list[dict[str, Any]]) -> list[dict[str, Any]]:
    grouped: dict[str, list[dict[str, str]]] = {}
    for row in metadata:
        if row["table_name"] not in BUSINESS_TABLES:
            continue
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
