"""Acesso somente leitura ao PostgreSQL."""

from collections.abc import Sequence
from typing import Any


class DatabaseError(RuntimeError):
    """Erro de acesso ao banco de dados."""


class PostgresDatabase:
    def __init__(self, database_url: str) -> None:
        if not database_url:
            raise DatabaseError("DATABASE_URL não configurada.")
        self.database_url = database_url
        self._connection: Any | None = None

    def connect(self) -> Any:
        if self._connection is not None and not self._connection.closed:
            return self._connection
        try:
            import psycopg2
        except ImportError as exc:
            raise DatabaseError("Dependência psycopg2-binary não instalada.") from exc
        self._connection = psycopg2.connect(self.database_url)
        return self._connection

    def execute_query(
        self, query: str, parameters: Sequence[Any] = ()
    ) -> list[dict[str, Any]]:
        normalized = query.lstrip().upper()
        if not (normalized.startswith("SELECT") or normalized.startswith("WITH")):
            raise DatabaseError("Somente consultas SELECT ou WITH são permitidas.")

        connection = self.connect()
        try:
            with connection.cursor() as cursor:
                cursor.execute("SET TRANSACTION READ ONLY")
                cursor.execute(query, parameters)
                columns = [column.name for column in cursor.description]
                rows = [dict(zip(columns, row)) for row in cursor.fetchall()]
            connection.rollback()
            return rows
        except Exception as exc:
            connection.rollback()
            raise DatabaseError(f"Falha ao executar consulta: {exc}") from exc

    def close(self) -> None:
        if self._connection is not None and not self._connection.closed:
            self._connection.close()
        self._connection = None

