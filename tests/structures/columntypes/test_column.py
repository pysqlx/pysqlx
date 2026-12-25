from datetime import datetime

import pytest

from pysqlx.dialects import Sqlite
from pysqlx.structures import (
    CharStringColumn,
    Clause,
    FloatColumn,
    IntegerColumn,
    Table,
    TextColumn,
)


def test_columns(local_table: Table) -> None:
    table = local_table

    assert len(table.columns) == 5

    for col in table.columns:
        assert col.structure_name == "column"
        assert col.table.table_name == table.table_name

    char_string_column, datetime_column, float_column, integer_column, text_column = table.columns

    assert isinstance(char_string_column, CharStringColumn)
    assert isinstance(float_column, FloatColumn)
    assert isinstance(integer_column, IntegerColumn)
    assert isinstance(text_column, TextColumn)

    assert char_string_column.column_name == "char_string_column"
    assert datetime_column.column_name == "datetime_column"
    assert float_column.column_name == "float_column"
    assert integer_column.column_name == "integer_column"
    assert text_column.column_name == "text_column"

    assert not char_string_column.is_unicode
    assert not char_string_column.is_fixed
    assert char_string_column.size == 255
    assert not char_string_column.is_primary_key
    assert not char_string_column.is_required

    assert not datetime_column.is_primary_key
    assert not datetime_column.is_required

    assert float_column.is_double
    assert not float_column.is_primary_key
    assert not float_column.is_required

    assert integer_column.n_bytes == 4
    assert not integer_column.is_identity
    assert not integer_column.is_primary_key
    assert not integer_column.is_required

    assert not text_column.is_unicode
    assert not text_column.is_primary_key
    assert not text_column.is_required


def _check_clause(sqlite_dialect: Sqlite, clause: Clause, output_str: str) -> bool:
    return sqlite_dialect.get_clause_string(clause) == output_str


def test_columns_simple_expressions(local_table: Table, sqlite_dialect: Sqlite) -> None:
    table = local_table

    assert len(table.columns) == 5

    char_string_column, datetime_column, float_column, integer_column, text_column = table.columns

    assert _check_clause(
        sqlite_dialect, (char_string_column == "hi"), "[char_string_column] = 'hi'"
    )

    assert _check_clause(
        sqlite_dialect, (char_string_column != "hi"), "[char_string_column] != 'hi'"
    )

    assert _check_clause(
        sqlite_dialect,
        (datetime_column > datetime(1998, 1, 1)),
        "[datetime_column] > '1998-01-01 00:00:00'",
    )

    assert _check_clause(
        sqlite_dialect,
        (datetime_column >= datetime(1998, 1, 1)),
        "[datetime_column] >= '1998-01-01 00:00:00'",
    )

    assert _check_clause(sqlite_dialect, (float_column < 10), "[float_column] < 10")

    assert _check_clause(sqlite_dialect, (float_column <= 10), "[float_column] <= 10")

    assert _check_clause(
        sqlite_dialect, (integer_column.is_between(9, 14)), "[integer_column] BETWEEN 9 AND 14"
    )

    assert _check_clause(
        sqlite_dialect,
        (integer_column.is_not_between(9, 14)),
        "[integer_column] NOT BETWEEN 9 AND 14",
    )

    assert _check_clause(
        sqlite_dialect, (integer_column.is_in_list((9, 14))), "[integer_column] IN ( 9, 14 )"
    )

    assert _check_clause(
        sqlite_dialect,
        (integer_column.is_not_in_list((9, 14))),
        "[integer_column] NOT IN ( 9, 14 )",
    )

    assert _check_clause(sqlite_dialect, (text_column.is_null()), "[text_column] IS NULL")

    assert _check_clause(sqlite_dialect, (text_column.is_not_null()), "[text_column] IS NOT NULL")

    assert _check_clause(
        sqlite_dialect, (text_column.is_like("test%")), "[text_column] LIKE 'test%'"
    )

    assert _check_clause(
        sqlite_dialect, (text_column.is_not_like("test%")), "[text_column] NOT LIKE 'test%'"
    )


def test_columns_simple_not_expressions(local_table: Table, sqlite_dialect: Sqlite) -> None:
    table = local_table

    assert len(table.columns) == 5

    char_string_column, datetime_column, float_column, integer_column, text_column = table.columns

    assert _check_clause(
        sqlite_dialect, (~(char_string_column == "hi")), "[char_string_column] != 'hi'"
    )

    assert _check_clause(
        sqlite_dialect, (~(char_string_column != "hi")), "[char_string_column] = 'hi'"
    )

    assert _check_clause(
        sqlite_dialect,
        (~(datetime_column > datetime(1998, 1, 1))),
        "[datetime_column] <= '1998-01-01 00:00:00'",
    )

    assert _check_clause(
        sqlite_dialect,
        (~(datetime_column >= datetime(1998, 1, 1))),
        "[datetime_column] < '1998-01-01 00:00:00'",
    )

    assert _check_clause(sqlite_dialect, (~(float_column < 10)), "[float_column] >= 10")

    assert _check_clause(sqlite_dialect, (~(float_column <= 10)), "[float_column] > 10")

    assert _check_clause(
        sqlite_dialect,
        (~(integer_column.is_between(9, 14))),
        "[integer_column] NOT BETWEEN 9 AND 14",
    )

    assert _check_clause(
        sqlite_dialect, (~(integer_column.is_in_list((9, 14)))), "[integer_column] NOT IN ( 9, 14 )"
    )

    assert _check_clause(sqlite_dialect, (~(text_column.is_null())), "[text_column] IS NOT NULL")

    assert _check_clause(sqlite_dialect, (~(text_column.is_not_null())), "[text_column] IS NULL")

    assert _check_clause(
        sqlite_dialect, (~(text_column.is_like("test%"))), "[text_column] NOT LIKE 'test%'"
    )


def test_columns_compound_expressions(local_table: Table, sqlite_dialect: Sqlite) -> None:
    table = local_table

    assert len(table.columns) == 5

    char_string_column, datetime_column, float_column, _, _ = table.columns

    assert _check_clause(
        sqlite_dialect,
        ((char_string_column == "hi") & (datetime_column > datetime(1998, 1, 1))),
        "([char_string_column] = 'hi') AND ([datetime_column] > '1998-01-01 00:00:00')",
    )

    assert _check_clause(
        sqlite_dialect,
        ((datetime_column >= datetime(1998, 1, 1)) | (float_column <= 10)),
        "([datetime_column] >= '1998-01-01 00:00:00') OR ([float_column] <= 10)",
    )

    assert _check_clause(
        sqlite_dialect,
        (
            ((char_string_column == "hi") & (datetime_column > datetime(1998, 1, 1)))
            | ((datetime_column >= datetime(1998, 1, 1)) | (float_column <= 10))
        ),
        "(([char_string_column] = 'hi') AND ([datetime_column] > '1998-01-01 00:00:00'))"
        " OR (([datetime_column] >= '1998-01-01 00:00:00') OR ([float_column] <= 10))",
    )


def test_columns_compound_not_expressions(local_table: Table, sqlite_dialect: Sqlite) -> None:
    table = local_table

    assert len(table.columns) == 5

    char_string_column, datetime_column, float_column, _, _ = table.columns

    assert _check_clause(
        sqlite_dialect,
        (~((char_string_column == "hi") & (datetime_column > datetime(1998, 1, 1)))),
        "([char_string_column] != 'hi') OR ([datetime_column] <= '1998-01-01 00:00:00')",
    )

    assert _check_clause(
        sqlite_dialect,
        (~((datetime_column >= datetime(1998, 1, 1)) | (float_column <= 10))),
        "([datetime_column] < '1998-01-01 00:00:00') AND ([float_column] > 10)",
    )

    assert _check_clause(
        sqlite_dialect,
        (
            ~(
                ((char_string_column == "hi") & (datetime_column > datetime(1998, 1, 1)))
                | ((datetime_column >= datetime(1998, 1, 1)) | (float_column <= 10))
            )
        ),
        "(([char_string_column] != 'hi') OR ([datetime_column] <= '1998-01-01 00:00:00'))"
        " AND (([datetime_column] < '1998-01-01 00:00:00') AND ([float_column] > 10))",
    )


def test_columns_in_list_values(local_table: Table, sqlite_dialect: Sqlite) -> None:
    column = local_table.columns[3]

    assert _check_clause(sqlite_dialect, column.is_in_list(()), "1 = 0")
    assert _check_clause(sqlite_dialect, ~column.is_in_list(()), "1 = 1")
    assert _check_clause(sqlite_dialect, column.is_not_in_list(()), "1 = 1")
    assert _check_clause(sqlite_dialect, ~column.is_not_in_list(()), "1 = 0")

    # An iterator is read once, however often the SQL is written.
    clause = column.is_in_list(iter((9, 14)))

    for _ in range(2):
        assert _check_clause(sqlite_dialect, clause, "[integer_column] IN ( 9, 14 )")
        assert _check_clause(sqlite_dialect, ~clause, "[integer_column] NOT IN ( 9, 14 )")


def test_clause_has_no_truth_value() -> None:
    table = Table(table_name="t")
    first = table.append_integer_column(column_name="a")
    second = table.append_integer_column(column_name="b")

    for combine in (
        lambda: (first == 1) and (second == 1),
        lambda: (first == 1) or (second == 1),
        lambda: not (first == 1),
        lambda: 1 < first < 5,
        lambda: first in [second],
    ):
        with pytest.raises(TypeError, match="neither true nor false"):
            combine()


def test_null_comparisons(sqlite_dialect: Sqlite) -> None:
    table = Table(table_name="t")
    column = table.append_integer_column(column_name="a")

    for clause, sql in (
        (column == None, "[a] IS NULL"),  # noqa: E711
        (column != None, "[a] IS NOT NULL"),  # noqa: E711
        (~(column == None), "[a] IS NOT NULL"),  # noqa: E711
        (column.max() == None, "MAX([a]) IS NULL"),  # noqa: E711
        (column.is_in_list((1, None)), "[a] IN ( 1 ) OR [a] IS NULL"),
        (column.is_in_list((None,)), "[a] IS NULL"),
        (column.is_not_in_list((1, None)), "[a] NOT IN ( 1 ) AND [a] IS NOT NULL"),
        (~column.is_in_list((None,)), "[a] IS NOT NULL"),
        (~column.is_not_between(1, 2), "[a] BETWEEN 1 AND 2"),
        (~column.is_not_like("x"), "[a] LIKE 'x'"),
    ):
        assert sqlite_dialect.get_clause_string(clause) == sql
