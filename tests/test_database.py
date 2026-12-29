from typing import Any

from src.database import PostgresDatabase


class FakeCursor:
    def __init__(self) -> None:
        self.statements: list[tuple[str, Any]] = []
        self.description = [type("Column", (), {"name": "value"})()]

    def __enter__(self) -> "FakeCursor":
        return self

    def __exit__(self, *_: Any) -> None:
        return None

    def execute(self, query: str, parameters: Any = ()) -> None:
        self.statements.append((query, parameters))

    def fetchall(self) -> list[tuple[int]]:
        return [(1,)]


class FakeConnection:
    closed = False

    def __init__(self) -> None:
        self.fake_cursor = FakeCursor()
        self.rollback_count = 0

    def cursor(self) -> FakeCursor:
        return self.fake_cursor

    def rollback(self) -> None:
        self.rollback_count += 1


def test_consulta_abre_transacao_somente_leitura() -> None:
    database = PostgresDatabase("unused")
    connection = FakeConnection()
    database._connection = connection

    rows = database.execute_query("SELECT 1 AS value")

    assert rows == [{"value": 1}]
    assert connection.fake_cursor.statements == [
        ("SET TRANSACTION READ ONLY", ()),
        ("SELECT 1 AS value", ()),
    ]
    assert connection.rollback_count == 1
