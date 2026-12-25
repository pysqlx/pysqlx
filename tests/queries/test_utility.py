from collections.abc import Callable

import pytest

from pysqlx.clients import ClientFactory
from pysqlx.exceptions import InvalidArgumentError
from pysqlx.queries import Query
from pysqlx.structures import Clause, Join, Schema, Table

client = ClientFactory.get_sqlite_client()

orders = Table(table_name="orders")
order_id = orders.append_integer_column(column_name="id")
total = orders.append_float_column(column_name="total")

customers = Table(table_name="customers")
customer_id = customers.append_integer_column(column_name="id")

other = orders.alias("other")
other_id = other.columns[0]

on_customer = Join(table=customers, condition=order_id == customer_id)

FOREIGN_CLAUSES = (
    customer_id == 1,
    total > customer_id,
    ~((total > 1) | customer_id.is_null()),
    customer_id.is_in_list(()),
    order_id.is_in_list((1, customer_id)),
    total.is_between(1, customer_id),
    customer_id.is_like("a"),
)


@pytest.mark.parametrize("clause", FOREIGN_CLAUSES)
@pytest.mark.parametrize(
    "build",
    (
        lambda clause: client.select(orders, condition=clause),
        lambda clause: client.select_distinct(orders, columns=[total], condition=clause),
        lambda clause: client.update(orders, condition=clause),
        lambda clause: client.delete(orders, condition=clause),
        lambda clause: client.union(
            table_list=[orders], query_list=[client.select(orders)], condition=clause
        ),
    ),
)
def test_condition_of_another_table(build: Callable[[Clause], Query], clause: Clause) -> None:
    with pytest.raises(InvalidArgumentError, match='invalid condition: column "id"'):
        build(clause)


def test_condition_of_the_table() -> None:
    clause = (order_id == 1) & ~total.is_in_list((1, order_id))

    client.select(orders, condition=clause)
    client.select_distinct(orders, columns=[total], condition=clause)
    client.update(orders, condition=clause)
    client.delete(orders, condition=clause)
    client.select(other, condition=other_id == 1)

    # Without joins, the names of a table and of its alias are the same.
    client.select(orders, condition=other_id == 1)


def test_condition_of_joined_tables() -> None:
    client.select(orders, joins=[on_customer], condition=customer_id == 1)
    client.select(
        orders,
        joins=[Join(table=other, condition=order_id < other_id)],
        condition=other_id > 1,
    )

    with pytest.raises(InvalidArgumentError, match="invalid condition"):
        client.select(orders, joins=[on_customer], condition=other_id == 1)

    with pytest.raises(InvalidArgumentError, match="invalid join condition"):
        client.select(orders, joins=[Join(table=customers, condition=order_id == other_id)])


def test_having_of_another_table() -> None:
    client.select(orders, columns=[total.sum()], having=orders.count() > 1)
    client.select(
        orders, columns=[total.sum()], joins=[on_customer], having=customer_id.max() > total.sum()
    )

    with pytest.raises(InvalidArgumentError, match="invalid having"):
        client.select(orders, columns=[total.sum()], having=customer_id.max() > 1)

    with pytest.raises(InvalidArgumentError, match="invalid having"):
        client.select(orders, columns=[total.sum()], having=total.sum() > customer_id.max())


def test_condition_which_is_no_clause() -> None:
    with pytest.raises(InvalidArgumentError, match='invalid condition of type "bool"'):
        client.select(orders, condition=True)  # type: ignore[arg-type]

    with pytest.raises(InvalidArgumentError, match='invalid condition of type "NoneType"'):
        client.delete(orders, condition=None)  # type: ignore[arg-type]


def test_condition_of_the_same_name_in_another_schema() -> None:
    first, second, default = (
        Table(table_name="orders", schema=schema) for schema in (Schema("s1"), Schema("s2"), None)
    )
    ids = [table.append_integer_column(column_name="id") for table in (first, second, default)]

    client.delete(first, condition=ids[2] == 1)

    with pytest.raises(InvalidArgumentError, match="invalid condition"):
        client.delete(first, condition=ids[1] == 1)


def test_condition_of_a_lost_table() -> None:
    lost_id = Table(table_name="orders").append_integer_column(column_name="id")

    with pytest.raises(InvalidArgumentError, match="invalid condition"):
        client.select(orders, condition=lost_id == 1)
