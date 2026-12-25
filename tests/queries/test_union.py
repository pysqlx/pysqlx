import pytest

from pysqlx.clients import ClientFactory
from pysqlx.exceptions import InvalidArgumentError
from pysqlx.structures import Table


def test_union_condition() -> None:
    client = ClientFactory.get_sqlite_client()
    tables = [Table(table_name="t0"), Table(table_name="t1")]
    a, b = (tables[0].append_integer_column(column_name=name) for name in "ab")
    c, d = (tables[1].append_integer_column(column_name=name) for name in "cd")

    for table, rows in zip(tables, (((1, 5), (2, 6)), ((5, 1), (6, 2))), strict=True):
        client.create(table).execute()
        client.insert(table).execute_many(parameters_list=rows)

    selects = [client.select(table) for table in tables]

    # The columns match by position, not by name or by their order in the table.
    assert client.union(
        table_list=tables,
        query_list=selects,
        columns_list=((a, b), (d, c)),
        is_all=True,
        ascend_by=[a],
        condition=(a > 1) & (b > a),
    ).execute() == ((2, 6), (2, 6))

    # A column which is not read from the first table has no position.
    for condition in (b > 1, c > 1):
        with pytest.raises(InvalidArgumentError, match="invalid condition"):
            client.union(
                table_list=tables,
                query_list=selects,
                columns_list=((a,), (c,)),
                condition=condition,
            )

    with pytest.raises(InvalidArgumentError, match="different numbers of columns"):
        client.union(table_list=tables, query_list=selects, columns_list=((a, b), (c,)))
