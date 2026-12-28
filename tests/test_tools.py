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
                    "table_name": "receitas",
                    "column_name": "id",
                    "data_type": "integer",
                },
                {
                    "table_name": "receitas",
                    "column_name": "nome",
                    "data_type": "text",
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

    assert result["tabela"] == "receitas"
    assert result["dados"][0]["nome"] == "Bolo de coco"
    assert database.calls[1][1] == ["%coco%", 10]
    assert 'FROM "public"."receitas"' in database.calls[1][0]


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

