import sys
from datetime import date, datetime, timedelta
from types import ModuleType
from typing import Any

import pytest

from pysqlx.clients import ClientFactory, MySqlClient
from pysqlx.exceptions import ConnectionFailedError, InvalidArgumentError
from pysqlx.structures import Database, IntegerColumn, Table

from .scenario import describe_indexes, run_scenario


def test_mysql_names() -> None:
    assert MySqlClient.get_client_name() == "MySqlClient"
    assert ClientFactory.get_dialects_names("pymysql") == ("mysql",)
    assert ClientFactory.get_preferred_drivers("pymysql", "mysql") == ("pymysql",)
    assert ClientFactory.get_system_drivers("pymysql") == ("pymysql",)


def test_mysql_invalid_arguments() -> None:
    with pytest.raises(InvalidArgumentError):
        ClientFactory.get_mysql_client(server_address="h", user_name="", user_pass="p")

    with pytest.raises(InvalidArgumentError):
        ClientFactory.get_mysql_client(
            server_address="h", user_name="u", user_pass="p", dialect_name="mssql"
        )


def test_mysql_connection_failure() -> None:
    with pytest.raises(ConnectionFailedError):
        ClientFactory.get_mysql_client(
            server_address="127.0.0.1", user_name="u", user_pass="p", server_port=1
        )


def test_mysql_connection_arguments(monkeypatch: pytest.MonkeyPatch) -> None:
    received: dict[str, Any] = {}

    class FakeConnection:
        def close(self) -> None:
            pass

    def connect(**arguments: Any) -> FakeConnection:
        received.update(arguments)
        return FakeConnection()

    module: Any = ModuleType("pymysql")
    module.connect = connect
    monkeypatch.setitem(sys.modules, "pymysql", module)

    ClientFactory.get_mysql_client(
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


def test_mysql_scenario(mysql_client: MySqlClient) -> None:
    run_scenario(mysql_client)


def test_mysql_database(mysql_client: MySqlClient) -> None:
    client = mysql_client

    database = Database(database_name="pysqlx database")
    table = Table(table_name="pysqlx table", database=database)
    column = table.append_integer_column(column_name="a column")

    if client.exists(database).execute():
        client.drop(database).execute()

    client.create(database).execute()
    client.create(table).execute()

    assert client.exists(database).execute() is True
    assert client.exists(table).execute() is True

    client.insert(table).execute(parameters=(7,))

    assert client.select(table, condition=column == 7).execute() == ((7,),)

    client.drop(table).execute()

    assert client.exists(table).execute() is False

    client.drop(database).execute()

    assert client.exists(database).execute() is False


def test_mysql_durations(mysql_client: MySqlClient) -> None:
    client = mysql_client
    table = Table(table_name="pysqlx_durations")
    table.append_time_column(column_name="a")

    if client.exists(table).execute():
        client.drop(table).execute()

    client.create(table).execute()

    # Not the time of a day, so the value stays what it is.
    rows = ((timedelta(hours=30),), (timedelta(hours=-1),))
    client.insert(table).execute_many(parameters_list=rows)

    assert set(client.select(table).execute()) == set(rows)

    client.drop(table).execute()


def test_mysql_indexes_and_character_sets(mysql_client: MySqlClient) -> None:
    client = mysql_client

    for sql in (
        "DROP TABLE IF EXISTS pysqlx_t",
        "CREATE TABLE pysqlx_t (a integer PRIMARY KEY, b varchar(50) CHARACTER SET latin1,"
        " c varchar(50) CHARACTER SET utf8mb4, d longtext CHARACTER SET latin1,"
        " UNIQUE KEY pysqlx_constraint (c, a), KEY pysqlx_descending (b DESC),"
        " KEY pysqlx_prefix (a, b(5)), FULLTEXT KEY pysqlx_fulltext (b))",
    ):
        client._execute(sql)

    described = describe_indexes(client, "pysqlx_t")
    columns = client.reflect("pysqlx_t").execute().columns
    client._execute("DROP TABLE pysqlx_t")

    assert described == [
        ("pysqlx_constraint", ["c", "a"], True),
        ("pysqlx_descending", ["b"], False),
    ]
    assert [getattr(col, "is_unicode", None) for col in columns] == [None, False, True, False]


def test_mysql_reflected_copy(mysql_client: MySqlClient) -> None:
    client = mysql_client

    for sql in (
        "DROP TABLE IF EXISTS pysqlx_t",
        "CREATE TABLE pysqlx_t (a int unsigned PRIMARY KEY, b varchar(20) DEFAULT 'it''s \\\\',"
        " c int DEFAULT 5, d date DEFAULT '2024-01-02', e datetime DEFAULT CURRENT_TIMESTAMP,"
        " f varchar(50) DEFAULT (CONCAT('x', 'y')), g tinyint unsigned, h varchar(5))",
    ):
        client._execute(sql)

    table = client.reflect("pysqlx_t").execute()
    client.drop(table).execute()

    assert [col.n_bytes for col in table.columns if isinstance(col, IntegerColumn)] == [8, 4, 2]
    assert table.columns[-1].default_value is None

    client.create(table).execute()
    client.insert(table, columns=[table.columns[0]]).execute(parameters=(2**32 - 1,))
    row = client.select(table).execute()[0]
    client.drop(table).execute()

    assert row[:4] == (2**32 - 1, "it's \\", 5, date(2024, 1, 2))
    assert isinstance(row[4], datetime)
    assert row[5:] == ("xy", None, None)
