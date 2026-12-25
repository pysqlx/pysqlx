import csv
import sqlite3
from datetime import datetime
from decimal import Decimal
from pathlib import Path

import pytest

from pysqlx.clients import ClientFactory, SqliteClient
from pysqlx.exceptions import InvalidArgumentError, PysqlxError, UnsupportedOperationError
from pysqlx.structures import Database, Join, Schema, Table

from .scenario import describe_indexes, run_scenario

parameters0 = (
    "some str",
    datetime(1988, 1, 1),
    10.0,
    101,
    "some text",
)

parameters1 = (
    "some str2",
    datetime(1998, 1, 1),
    10.0,
    101,
    "some text",
)

_std_dir = Path(__file__).parent.parent / "std"


def test_sqlite_client(sqlite_client: SqliteClient, local_table: Table, tmp_path: Path) -> None:
    client = sqlite_client
    table = local_table

    assert not client.exists(table).execute()

    client.create(table).execute()

    assert client.exists(table).execute()

    client.drop(table).execute()

    assert not client.exists(table).execute()

    client.create(table).execute()

    assert client.exists(table).execute()

    assert client.is_empty(table).execute()

    query = client.insert(table)

    query.execute(parameters=parameters0)

    assert not client.is_empty(table).execute()

    assert client.count_rows(table).execute() == 1

    client.truncate(table).execute()

    assert client.is_empty(table).execute()

    assert client.count_rows(table).execute() == 0

    query.execute_many(parameters_list=[parameters0] * 5 + [parameters1] * 5)

    assert client.count_rows(table).execute() == 10

    ret = client.select_distinct(table, columns=[table.columns[0]]).execute()

    assert ret == (("some str",), ("some str2",))

    ret = client.select(
        table,
        columns=table.columns[1:3],
        limit=3,
        ascend_by=[table.columns[0]],
        condition=table.columns[1] == parameters0[1],
    ).execute()

    assert ret == (
        (parameters0[1], 10.0),
        (parameters0[1], 10.0),
        (parameters0[1], 10.0),
    )

    client.update(
        table, columns=table.columns[1:3], condition=table.columns[1] == parameters0[1]
    ).execute(parameters=(datetime(1990, 1, 1), 20.0))

    ret = client.select(
        table,
        columns=table.columns[1:3],
        limit=3,
        ascend_by=[table.columns[0]],
        condition=table.columns[1] == datetime(1990, 1, 1),
    ).execute()

    assert ret == (
        (datetime(1990, 1, 1), 20.0),
        (datetime(1990, 1, 1), 20.0),
        (datetime(1990, 1, 1), 20.0),
    )

    assert client.count_rows(table).execute() == 10

    database_name = client.database_name
    assert database_name is not None

    backup_db = ClientFactory.get_sqlite_client(
        directory_path=str(tmp_path),
        dialect_name=client.dialect_name,
        driver_name="disk",
        database_name=database_name,
    )

    client.backup_to(backup_db)

    assert backup_db.select(table).execute() == client.select(table).execute()

    del backup_db

    assert (tmp_path / (database_name + ".db")).is_file()

    with open(_std_dir / (database_name + ".csv"), newline="") as std_file:
        header, *std_rows = csv.reader(std_file)

    assert header == [col.column_name for col in table.columns]

    assert client.select(table).execute() == tuple(
        (row[0], datetime.fromisoformat(row[1]), float(row[2]), int(row[3]), row[4])
        for row in std_rows
    )

    client.delete(table, condition=table.columns[1] == datetime(1990, 1, 1)).execute()

    ret = client.select(
        table,
        columns=table.columns[1:3],
        limit=3,
        ascend_by=[table.columns[0]],
        condition=table.columns[1] == datetime(1990, 1, 1),
    ).execute()

    assert ret == tuple()

    assert client.count_rows(table).execute() == 5


def test_sqlite_client_union(sqlite_client: SqliteClient) -> None:
    client = sqlite_client

    table0 = Table(table_name="t0")
    t0_city_col = table0.append_char_string_column(column_name="city")
    table0.append_char_string_column(column_name="country")
    client.create(table0).execute()

    table1 = Table(table_name="t1")
    t1_city_col = table1.append_char_string_column(column_name="city")
    table1.append_char_string_column(column_name="customer")
    client.create(table1).execute()

    client.insert(table0).execute_many(
        parameters_list=(
            ("Los Angles", "US"),
            ("NYC", "US"),
            ("London", "UK"),
        )
    )

    client.insert(table1).execute_many(
        parameters_list=(
            ("Miami", "US"),
            ("Paris", "France"),
            ("Cairo", "EG"),
        )
    )

    q = client.union(
        table_list=(table0, table1),
        query_list=(
            client.select(
                table0,
                columns=[t0_city_col],
            ),
            client.select(
                table1,
                columns=[t1_city_col],
            ),
        ),
        columns_list=((t0_city_col,), (t1_city_col,)),
        is_all=False,
        descend_by=[t0_city_col],
    )

    ret = q.execute()

    assert ret == (("Paris",), ("NYC",), ("Miami",), ("Los Angles",), ("London",), ("Cairo",))

    q = client.union(
        table_list=(table0, table1),
        query_list=(
            client.select(
                table0,
                columns=[t0_city_col],
            ),
            client.select(
                table1,
                columns=[t1_city_col],
            ),
        ),
        columns_list=((t0_city_col,), (t1_city_col,)),
        is_all=True,
        descend_by=[t0_city_col],
    )

    ret = q.execute()

    assert ret == (("Paris",), ("NYC",), ("Miami",), ("Los Angles",), ("London",), ("Cairo",))


def test_sqlite_scenario(sqlite_client: SqliteClient) -> None:
    run_scenario(sqlite_client)


def test_sqlite_microseconds_in_query_string(sqlite_client: SqliteClient) -> None:
    client = sqlite_client
    table = Table(table_name="events")
    created = table.append_datetime_column(column_name="created")
    value = datetime(2024, 1, 2, 3, 4, 5, 678900)

    client.create(table).execute()
    client.insert(table).execute(parameters=(value,))

    query = client.select(table, condition=created == value)
    query_string = client.get_query_string(query)

    assert query.execute() == ((value,),)
    assert "'2024-01-02 03:04:05.678900'" in query_string

    # The SQL shown for reading finds the same row as the query.
    rows = client._connection.execute(query_string).fetchall()
    assert rows == [("2024-01-02 03:04:05.678900",)]


def test_sqlite_decimal_digits(sqlite_client: SqliteClient) -> None:
    client = sqlite_client
    table = Table(table_name="amounts")
    amount = table.append_decimal_column(column_name="amount", precision=20, scale=3)
    values = [
        Decimal("999999999999.998"),
        Decimal("999999999999.999"),
        Decimal("-0.001"),
        Decimal("9.500"),
        Decimal("10"),
    ]

    client.create(table).execute()
    client.insert(table).execute_many(parameters_list=[(value,) for value in values])

    # Up to 15 significant digits, the values are kept, compared and sorted exactly.
    rows = client.select(table, ascend_by=[amount]).execute()
    assert rows == tuple((value,) for value in sorted(values))

    for value in values:
        assert client.select(table, condition=amount == value).execute() == ((value,),)

    # A longer value is stored if SQLite keeps it, such as a whole number.
    client.truncate(table).execute()
    client.insert(table).execute_many(
        parameters_list=[(Decimal("4.44945277768525E+17"),), (Decimal("123456789012345678"),)]
    )

    for value in (Decimal("4.44945277768525E+17"), Decimal("123456789012345678")):
        assert client.select(table, condition=amount == value).execute() == ((value,),)

    client.delete(table, condition=amount > Decimal("2E+17")).execute()

    # A value which would be rounded is refused, and nothing is stored.
    for refused in (
        Decimal("12345678901234567.891"),
        Decimal("0.1234567890123456789"),
        Decimal("123456789012345678901"),
        Decimal("1E-400"),
        "12345678901234567.891",
    ):
        with pytest.raises(InvalidArgumentError, match='"amount" has more digits'):
            client.insert(table).execute(parameters=(refused,))

        with pytest.raises(InvalidArgumentError):
            client.insert(table).execute_many(parameters_list=[(1,), (refused,)])

        with pytest.raises(InvalidArgumentError):
            client.update(table, condition=amount > 0).execute(parameters=(refused,))

    assert client.select(table).execute() == ((Decimal("123456789012345678"),),)


def test_sqlite_decimal_in_character_column(sqlite_client: SqliteClient) -> None:
    client = sqlite_client
    table = Table(table_name="amounts")
    table.append_char_string_column(column_name="amount")
    client.create(table).execute()

    client.insert(table).execute(parameters=(Decimal("12345678901234567.891"),))
    assert client.select(table).execute() == (("12345678901234567.891",),)


def test_sqlite_defaults(tmp_path: Path) -> None:
    memory_client = ClientFactory.get_sqlite_client()

    assert memory_client.dialect_name == "sqlite"
    assert memory_client.database_name is None

    table = Table(table_name="t")
    table.append_integer_column(column_name="a")

    with ClientFactory.get_sqlite_client(
        directory_path=str(tmp_path), database_name="shop"
    ) as disk_client:
        disk_client.create(table).execute()

    assert (tmp_path / "shop.db").is_file()


def test_sqlite_invalid_arguments(tmp_path: Path) -> None:
    with pytest.raises(InvalidArgumentError):
        ClientFactory.get_sqlite_client(driver_name="nope")

    with pytest.raises(InvalidArgumentError):
        ClientFactory.get_sqlite_client(dialect_name="mssql")

    with pytest.raises(InvalidArgumentError):
        ClientFactory.get_sqlite_client(database_name="")

    with pytest.raises(InvalidArgumentError):
        ClientFactory.get_sqlite_client(driver_name="disk")

    with pytest.raises(InvalidArgumentError):
        ClientFactory.get_sqlite_client(directory_path=str(tmp_path / "missing"))

    with pytest.raises(InvalidArgumentError):
        ClientFactory.get_sqlite_client(directory_path=str(tmp_path))

    # The name of the database must not lead out of the directory.
    for database_name in ("../outside", "a/b", "..", "."):
        with pytest.raises(InvalidArgumentError):
            ClientFactory.get_sqlite_client(
                directory_path=str(tmp_path), database_name=database_name
            )

    assert list(tmp_path.parent.glob("outside.db")) == []

    # The exceptions of the package are also the RuntimeError of earlier versions.
    with pytest.raises(RuntimeError):
        ClientFactory.get_sqlite_client(driver_name="nope")


def test_sqlite_close() -> None:
    client = ClientFactory.get_sqlite_client()
    table = Table(table_name="t")
    table.append_integer_column(column_name="a")

    assert bool(client.is_closed) is False

    with client as same_client:
        assert same_client is client
        client.create(table).execute()

    assert bool(client.is_closed) is True

    client.close()

    with pytest.raises(PysqlxError):
        client.count_rows(table).execute()


def test_sqlite_close_rolls_back(tmp_path: Path) -> None:
    table = Table(table_name="t")
    table.append_integer_column(column_name="a")

    def connect() -> SqliteClient:
        return ClientFactory.get_sqlite_client(directory_path=str(tmp_path), database_name="db")

    with connect() as client:
        client.create(table).execute()
        client.begin()
        client.insert(table).execute(parameters=(1,))

    with connect() as client:
        assert client.count_rows(table).execute() == 0


def test_sqlite_unsupported() -> None:
    client = ClientFactory.get_sqlite_client()
    table = Table(table_name="t")
    table.append_integer_column(column_name="a")

    with pytest.raises(UnsupportedOperationError):
        client.create(Database(database_name="d")).execute()

    with pytest.raises(UnsupportedOperationError):
        client.exists(Schema(schema_name="s")).execute()

    with pytest.raises(UnsupportedOperationError):
        client.create(table).execute_many(parameters_list=[(1,)])

    with pytest.raises(UnsupportedOperationError):
        client.select(table).execute_many(parameters_list=[(1,)])


def test_sqlite_condition_of_another_object_for_the_table() -> None:
    client = ClientFactory.get_sqlite_client()
    table = Table("t")
    key = table.append_integer_column("id", is_primary_key=True)
    client.create(table).execute()
    client.insert(table).execute_many([(1,), (2,), (3,)])

    reflected = client.reflect("t").execute()
    alias = table.alias("a")

    assert client.select(reflected, condition=key == 1).execute() == ((1,),)
    assert client.select(alias, condition=key == 1).execute() == ((1,),)
    assert client.select_distinct(
        reflected, columns=reflected.columns, condition=key == 1
    ).execute() == ((1,),)
    client.delete(reflected, key == 2).execute()
    assert client.count_rows(table).execute() == 2

    # With a join, the reflected table and the alias are two tables.
    join = Join(alias, reflected.columns[0] == alias.columns[0])
    assert client.select(
        reflected, columns=reflected.columns, joins=[join], condition=key == 1
    ).execute() == ((1,),)

    with pytest.raises(InvalidArgumentError):
        client.select(alias, joins=[Join(table.alias("b"), key == 1)])

    # A union replaces the columns of its condition, so it needs its own.
    with pytest.raises(InvalidArgumentError):
        client.union(
            table_list=[reflected, table],
            query_list=[client.select(reflected), client.select(table)],
            condition=key == 1,
        )

    other = Table("u").append_integer_column("id")

    with pytest.raises(InvalidArgumentError):
        client.select(table, condition=other == 1)


def test_sqlite_indexes(sqlite_client: SqliteClient) -> None:
    client = sqlite_client

    for sql in (
        "CREATE TABLE pysqlx_t (a text PRIMARY KEY, b text, c integer, UNIQUE (c, a))",
        "CREATE INDEX pysqlx_descending ON pysqlx_t (b DESC)",
        "CREATE INDEX pysqlx_expression ON pysqlx_t (c, lower(b))",
        "CREATE INDEX pysqlx_partial ON pysqlx_t (b) WHERE c > 1",
    ):
        client._execute(sql)

    assert describe_indexes(client, "pysqlx_t") == [
        ("pysqlx_descending", ["b"], False),
        ("sqlite_autoindex_pysqlx_t_2", ["c", "a"], True),
    ]


def test_sqlite_index_of_generated_column(sqlite_client: SqliteClient) -> None:
    client = sqlite_client
    client._execute(
        "CREATE TABLE pysqlx_t (a integer, b integer GENERATED ALWAYS AS (a * 2))",
    )
    client._execute("CREATE INDEX pysqlx_generated ON pysqlx_t (b)")

    assert describe_indexes(client, "pysqlx_t") == []


def test_sqlite_json_aggregates() -> None:
    client = ClientFactory.get_sqlite_client()
    table = Table("t")
    key = table.append_integer_column("id")
    data = table.append_json_column("data")
    client.create(table).execute()
    client.insert(table).execute_many([(1, "a"), (2, {"x": 1})])

    for value, expected in (("a", 1), ({"x": 1}, 2)):
        assert client.select(
            table, columns=[key], group_by=[key], having=data.max() == value
        ).execute() == ((expected,),)
        assert client.select(
            table, columns=[key], group_by=[key], having=data.min() != value
        ).execute() == ((3 - expected,),)


def test_sqlite_failed_commit(tmp_path: Path) -> None:
    table = Table(table_name="t")
    table.append_integer_column(column_name="a")

    def connect() -> SqliteClient:
        client = ClientFactory.get_sqlite_client(
            directory_path=str(tmp_path), driver_name="disk", database_name="shop"
        )
        client._execute("PRAGMA busy_timeout = 0")
        return client

    with connect() as reader, connect() as writer:
        reader.create(table).execute()
        reader.insert(table).execute(parameters=(1,))
        reader.begin()
        assert reader.count_rows(table).execute() == 1

        # The open transaction of the reader makes the commit fail.
        with pytest.raises(sqlite3.OperationalError, match="locked"):
            with writer.transaction():
                writer.insert(table).execute(parameters=(2,))

        assert writer.is_in_transaction is False
        reader.commit()

        with writer.transaction():
            writer.insert(table).execute(parameters=(3,))

        assert reader.select(table).execute() == ((1,), (3,))


def test_sqlite_transaction_keeps_the_error(sqlite_client: SqliteClient) -> None:
    client = sqlite_client

    for finish in (client.rollback, client.commit, client.close):
        with pytest.raises(ZeroDivisionError):
            with client.transaction():
                finish()
                raise ZeroDivisionError


def test_sqlite_invalid_decimal(sqlite_client: SqliteClient) -> None:
    client = sqlite_client
    table = Table(table_name="t")
    table.append_decimal_column(column_name="a")
    client.create(table).execute()

    with pytest.raises(InvalidArgumentError, match="not a number"):
        client.insert(table).execute(parameters=("abc",))

    client.insert(table).execute_many(parameters_list=[])
    assert client.select(table).execute() == ()


def test_sqlite_foreign_key_to_a_missing_table(sqlite_client: SqliteClient) -> None:
    client = sqlite_client
    client._execute("CREATE TABLE t (id integer PRIMARY KEY, a integer REFERENCES missing (id))")

    table = client.reflect("t").execute()

    assert [column.column_name for column in table.columns] == ["id", "a"]
    assert table.foreign_keys == []


def test_sqlite_names_and_identity(sqlite_client: SqliteClient) -> None:
    client = sqlite_client
    table = Table(table_name='a]"b')
    column = table.append_integer_column(column_name="x]", is_primary_key=True, default_value=7)
    table.append_integer_column(column_name="autoincrement_flag")
    client.create(table).execute()
    client.insert(table).execute(parameters=(1, 2))

    assert client.select(table, condition=column == 1).execute() == ((1, 2),)

    reflected = client.reflect(table.table_name).execute()

    assert [col.is_identity for col in reflected.columns] == [False, False]
    assert reflected.columns[0].default_value == "7"

    counters = Table(table_name="counters")
    counters.append_integer_column(column_name="a", is_identity=True)

    with pytest.raises(InvalidArgumentError, match="only primary key"):
        client.create(counters).execute()


def test_sqlite_prepared_queries_do_not_change(sqlite_client: SqliteClient) -> None:
    client = sqlite_client
    table = Table(table_name="t")
    first = table.append_integer_column(column_name="a")
    client.create(table).execute()

    insert, select = client.insert(table), client.select(table)
    table.append_integer_column(column_name="b")
    insert.execute(parameters=(1,))

    assert select.execute() == ((1,),)

    with pytest.raises(InvalidArgumentError, match="empty columns"):
        client.update(table, columns=[], condition=first == 1)

    with pytest.raises(InvalidArgumentError, match="no columns"):
        client.select(Table(table_name="empty"))


def test_unknown_providers_and_dialects() -> None:
    with pytest.raises(InvalidArgumentError):
        ClientFactory.get_dialects_names("nope")

    with pytest.raises(InvalidArgumentError):
        ClientFactory.get_preferred_drivers("sqlite3", "nope")
