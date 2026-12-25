import sys
from types import ModuleType
from typing import Any

import pytest

from pysqlx.clients import ClientFactory, PostgreSqlClient
from pysqlx.exceptions import ConnectionFailedError, InvalidArgumentError
from pysqlx.structures import Schema, Table

from .scenario import describe_indexes, run_scenario


def test_postgresql_names() -> None:
    assert PostgreSqlClient.get_client_name() == "PostgreSqlClient"
    assert ClientFactory.get_dialects_names("psycopg") == ("postgresql",)
    assert ClientFactory.get_preferred_drivers("psycopg", "postgresql") == ("psycopg",)
    assert ClientFactory.get_system_drivers("psycopg") == ("psycopg",)


def test_postgresql_invalid_arguments() -> None:
    with pytest.raises(InvalidArgumentError):
        ClientFactory.get_postgresql_client(server_address="", user_name="u", user_pass="p")

    with pytest.raises(InvalidArgumentError):
        ClientFactory.get_postgresql_client(
            server_address="h", user_name="u", user_pass="p", dialect_name="mysql"
        )


def test_postgresql_connection_failure() -> None:
    with pytest.raises(ConnectionFailedError):
        ClientFactory.get_postgresql_client(
            server_address="127.0.0.1", user_name="u", user_pass="p", server_port=1
        )


def test_postgresql_connection_arguments(monkeypatch: pytest.MonkeyPatch) -> None:
    received: dict[str, Any] = {}

    class FakeConnection:
        def close(self) -> None:
            pass

    def connect(**arguments: Any) -> FakeConnection:
        received.update(arguments)
        return FakeConnection()

    module: Any = ModuleType("psycopg")
    module.connect = connect
    monkeypatch.setitem(sys.modules, "psycopg", module)

    ClientFactory.get_postgresql_client(
        server_address="h",
        user_name="u",
        user_pass="p",
        server_port=1234,
        database_name="shop",
        connection_options={"connect_timeout": 5, "host": "other", "autocommit": False},
    )

    # The options are passed on, but cannot replace the arguments of the client.
    assert received["connect_timeout"] == 5
    assert (received["host"], received["user"], received["password"]) == ("h", "u", "p")
    assert (received["port"], received["autocommit"]) == (1234, True)
    assert "shop" in received.values()


def test_postgresql_scenario(postgresql_client: PostgreSqlClient) -> None:
    run_scenario(postgresql_client)


def test_postgresql_schema(postgresql_client: PostgreSqlClient) -> None:
    client = postgresql_client

    schema = Schema(schema_name="pysqlx schema")
    table = Table(table_name="pysqlx table", schema=schema)
    column = table.append_integer_column(column_name="a column")

    if client.exists(table).execute():
        client.drop(table).execute()

    if client.exists(schema).execute():
        client.drop(schema).execute()

    client.create(schema).execute()
    client.create(table).execute()

    assert client.exists(schema).execute() is True
    assert client.exists(table).execute() is True

    client.insert(table).execute(parameters=(7,))

    assert client.select(table, condition=column == 7).execute() == ((7,),)

    client.drop(table).execute()
    client.drop(schema).execute()

    assert client.exists(table).execute() is False
    assert client.exists(schema).execute() is False


def test_postgresql_foreign_keys_with_the_same_name(postgresql_client: PostgreSqlClient) -> None:
    client = postgresql_client

    # A name of a foreign key is only unique within its table.
    for sql in (
        "DROP TABLE IF EXISTS pysqlx_a, pysqlx_b, pysqlx_x, pysqlx_y",
        "CREATE TABLE pysqlx_x (x_id integer, x_line integer, PRIMARY KEY (x_line, x_id))",
        "CREATE TABLE pysqlx_y (y_id integer PRIMARY KEY)",
        "CREATE TABLE pysqlx_a (a_id integer, a_line integer, CONSTRAINT pysqlx_same"
        " FOREIGN KEY (a_id, a_line) REFERENCES pysqlx_x (x_id, x_line))",
        "CREATE TABLE pysqlx_b (b_id integer, CONSTRAINT pysqlx_same"
        " FOREIGN KEY (b_id) REFERENCES pysqlx_y (y_id))",
    ):
        client._execute(sql)

    described = [
        [
            (
                [col.column_name for col in foreign_key.columns],
                foreign_key.reference_table.table_name,
                [col.column_name for col in foreign_key.reference_columns],
            )
            for foreign_key in client.reflect(table_name).execute().foreign_keys
        ]
        for table_name in ("pysqlx_a", "pysqlx_b")
    ]

    client._execute("DROP TABLE pysqlx_a, pysqlx_b, pysqlx_x, pysqlx_y")

    assert described == [
        [(["a_id", "a_line"], "pysqlx_x", ["x_id", "x_line"])],
        [(["b_id"], "pysqlx_y", ["y_id"])],
    ]


def test_postgresql_indexes(postgresql_client: PostgreSqlClient) -> None:
    client = postgresql_client

    for sql in (
        "DROP TABLE IF EXISTS pysqlx_t",
        "CREATE TABLE pysqlx_t (a integer PRIMARY KEY, b text, c integer,"
        " CONSTRAINT pysqlx_constraint UNIQUE (c, a))",
        "CREATE INDEX pysqlx_include ON pysqlx_t (b DESC) INCLUDE (c)",
        "CREATE INDEX pysqlx_expression ON pysqlx_t (c, lower(b))",
        "CREATE INDEX pysqlx_partial ON pysqlx_t (b) WHERE c > 1",
        "CREATE INDEX pysqlx_hash ON pysqlx_t USING hash (b)",
    ):
        client._execute(sql)

    described = describe_indexes(client, "pysqlx_t")
    client._execute("DROP TABLE pysqlx_t")

    assert described == [
        ("pysqlx_constraint", ["c", "a"], True),
        ("pysqlx_include", ["b"], False),
    ]
