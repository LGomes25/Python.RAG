from src.tools import ToolRegistry


class FakeDatabase:
    def __init__(self) -> None:
        self.calls: list[tuple[str, tuple]] = []

    def execute_query(self, query: str, parameters: tuple = ()) -> list[dict]:
        self.calls.append((query, parameters))
        return [{"resultado": "ok"}]


def test_consultar_pedidos_usa_parametros() -> None:
    database = FakeDatabase()
    registry = ToolRegistry(database)  # type: ignore[arg-type]

    result = registry.execute(
        "consultar_pedidos",
        {"data_inicio": "2026-01-01", "cliente_id": 42},
    )

    assert result == [{"resultado": "ok"}]
    assert database.calls[0][1] == (
        "2026-01-01",
        "2026-01-01",
        None,
        None,
        42,
        42,
    )


def test_consultar_pedidos_inclui_prazo_e_itens_detalhados() -> None:
    database = FakeDatabase()
    registry = ToolRegistry(database)  # type: ignore[arg-type]

    registry.consultar_pedidos()

    query = " ".join(database.calls[0][0].split())
    assert 'o."DataEntrega" AS data_entrega' in query
    assert 'o."HoraEntrega" AS hora_entrega' in query
    assert 'LEFT JOIN "public".itens_orcamento i' in query
    assert 'LEFT JOIN "public".produtos pr' in query
    assert "'produto_nome', pr.nome_publico" in query
    assert "'quantidade', i.\"Quantidade\"" in query
    assert "json_agg" in query


def test_buscar_cliente_escapa_wildcards_do_psycopg() -> None:
    database = FakeDatabase()
    registry = ToolRegistry(database)  # type: ignore[arg-type]

    registry.buscar_cliente(nome="Ana")

    query, parameters = database.calls[0]
    assert "ILIKE '%%' || %s::text || '%%'" in query
    assert parameters == (None, None, "Ana", "Ana")


def test_ferramenta_desconhecida_retorna_erro() -> None:
    registry = ToolRegistry(FakeDatabase())  # type: ignore[arg-type]

    try:
        registry.execute("inexistente", {})
    except RuntimeError as exc:
        assert "desconhecida" in str(exc)
    else:
        raise AssertionError("Era esperado ToolError")


class MetadataDatabase:
    def __init__(self) -> None:
        self.calls: list[tuple[str, tuple]] = []

    def execute_query(self, query: str, parameters: tuple = ()) -> list[dict]:
        self.calls.append((query, parameters))
        if "information_schema.columns" in query:
            return [
                {
                    "table_name": "receitas_completas",
                    "column_name": "Id",
                    "data_type": "integer",
                },
                {
                    "table_name": "receitas_completas",
                    "column_name": "Nome",
                    "data_type": "text",
                },
                {
                    "table_name": "AspNetUsers",
                    "column_name": "PasswordHash",
                    "data_type": "integer",
                },
            ]
        return [{"id": 1, "nome": "Bolo de coco"}]


def test_consultar_dados_encontra_tabela_e_parametriza_filtro() -> None:
    database = MetadataDatabase()
    registry = ToolRegistry(database, schema="public")  # type: ignore[arg-type]

    result = registry.execute(
        "consultar_dados",
        {"entidade": "receitas", "filtros": {"nome": "coco"}, "limite": 10},
    )

    assert result["tabela"] == "receitas_completas"
    assert result["dados"][0]["nome"] == "Bolo de coco"
    assert database.calls[1][1] == ["%coco%", 10]
    assert 'FROM "public"."receitas_completas"' in database.calls[1][0]
    assert "PasswordHash" not in repr(result)


def test_listar_entidades_exclui_tabelas_de_autenticacao() -> None:
    database = MetadataDatabase()
    registry = ToolRegistry(database)  # type: ignore[arg-type]

    entities = registry.listar_entidades()

    assert [entity["tabela"] for entity in entities] == ["receitas_completas"]
    assert "AspNetUsers" not in database.calls[0][1][1]


def test_consultar_dados_rejeita_coluna_desconhecida() -> None:
    database = MetadataDatabase()
    registry = ToolRegistry(database, schema="public")  # type: ignore[arg-type]

    try:
        registry.execute(
            "consultar_dados",
            {"entidade": "receitas", "filtros": {"senha": "x"}},
        )
    except RuntimeError as exc:
        assert "não existe" in str(exc)
    else:
        raise AssertionError("Era esperado ToolError")


def test_estoque_informa_que_nao_existe_saldo_no_schema() -> None:
    registry = ToolRegistry(FakeDatabase())  # type: ignore[arg-type]

    result = registry.verificar_estoque(7)

    assert result["status"] == "indisponivel"
    assert "não representam o saldo atual" in result["motivo"]

