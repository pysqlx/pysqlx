from datetime import date, datetime, time
from decimal import Decimal

import pytest

from pysqlx.clients import ClientFactory
from pysqlx.dialects import Dialect, PostgreSql
from pysqlx.exceptions import UnsupportedOperationError
from pysqlx.structures import Structure


def test_dialect_is_abstract() -> None:
    with pytest.raises(TypeError):
        Dialect(dialect_name="x")  # type: ignore[abstract]


def test_dialect_literals() -> None:
    dialect = PostgreSql()

    assert dialect.get_literal_string(None) == "NULL"
    assert dialect.get_literal_string(3) == "3"
    assert dialect.get_literal_string(1.5) == "1.5"
    assert dialect.get_literal_string(Decimal("1.50")) == "'1.50'"
    assert dialect.get_literal_string(date(2024, 1, 2)) == "'2024-01-02'"
    assert dialect.get_literal_string(datetime(2024, 1, 2, 3, 4, 5, 678)) == (
        "'2024-01-02 03:04:05.000678'"
    )
    assert dialect.get_literal_string(time(3, 4, 5)) == "'03:04:05'"
    assert dialect.get_literal_string(time(3, 4, 5, 6)) == "'03:04:05.000006'"


def test_dialect_unsupported_structure() -> None:
    client = ClientFactory.get_sqlite_client()

    with pytest.raises(UnsupportedOperationError):
        client.create(Structure(structure_name="view")).execute()
