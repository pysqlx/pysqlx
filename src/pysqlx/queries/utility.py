"""Validation helpers of the queries."""

from collections.abc import Iterable, Sequence

from ..exceptions import InvalidArgumentError
from ..structures import Aggregate, Clause, Column


def has_col(col: Column, cols_all: Iterable[Column]) -> bool:
    """Check that a column is among the allowed ones.

    Columns are compared by identity, because ``==`` on a column creates a
    clause.

    :param col: the column to check
    :param cols_all: the allowed columns
    :returns: whether the column is one of the allowed columns
    """
    return any(col is other for other in cols_all)


def check_cols(cols: Iterable[Column], cols_all: Sequence[Column]) -> bool:
    """Check that columns are among the allowed ones.

    :param cols: the columns to check
    :param cols_all: the allowed columns
    :returns: whether every column is one of the allowed columns
    """
    return all(has_col(col, cols_all) for col in cols)


def is_same_name(col0: Column, col1: Column, is_qualified: bool) -> bool:
    """Check that two columns are written in the same way in a condition.

    This holds for the same column of two objects which describe one table,
    such as one written by hand and one read with a reflect query.

    :param col0: the first column
    :param col1: the second column
    :param is_qualified: whether the query writes the columns with their table
    :returns: whether both name the same column of the same table
    """
    try:
        table0, table1 = col0.table, col1.table
    except InvalidArgumentError:
        # A column refers to its table weakly, and the table is gone.
        return False

    if col0.column_name != col1.column_name or table0.table_name != table1.table_name:
        return False

    database0, database1 = (
        table.database.database_name if table.database else None for table in (table0, table1)
    )
    schema0, schema1 = (
        table.schema.schema_name if table.schema else None for table in (table0, table1)
    )

    if is_qualified:
        return (table0.alias_name, database0, schema0) == (table1.alias_name, database1, schema1)

    # A table without a database or a schema is in the default one, whose name
    # is not known here.
    return (database0 is None or database1 is None or database0 == database1) and (
        schema0 is None or schema1 is None or schema0 == schema1
    )


def check_clause(
    clause: Clause,
    cols_all: Sequence[Column],
    argument_name: str,
    is_qualified: bool = False,
    is_exact: bool = False,
) -> None:
    """Check that a clause only uses the allowed columns.

    :param clause: the clause to check
    :param cols_all: the allowed columns
    :param argument_name: what the clause is to the query, for the message of
        the error
    :param is_qualified: whether the query writes the columns with their
        table, as it does with joins
    :param is_exact: whether to refuse a column of another object for the
        same table
    :raises InvalidArgumentError: if the argument is not a clause, or if it
        uses another column
    """
    if not isinstance(clause, Clause):
        raise InvalidArgumentError(f'invalid {argument_name} of type "{type(clause).__name__}"')

    for col in clause.get_columns():
        if not has_col(col, cols_all) and (
            is_exact or not any(is_same_name(col, allowed, is_qualified) for allowed in cols_all)
        ):
            raise InvalidArgumentError(
                f'invalid {argument_name}: column "{col.column_name}" is not part of the query'
            )


def check_order_by_items(
    items: Iterable[Column | Aggregate],
    cols_all: Sequence[Column],
) -> bool:
    """Check that columns, and the columns of aggregates, are among the allowed ones.

    :param items: the columns and the aggregates to check
    :param cols_all: the allowed columns
    :returns: whether every item is an allowed column, or an aggregate which
        counts rows or is computed from an allowed column
    """
    return all(
        item.column is None or has_col(item.column, cols_all)
        if isinstance(item, Aggregate)
        else has_col(item, cols_all)
        for item in items
    )


def is_same_item(item0: Column | Aggregate, item1: Column | Aggregate) -> bool:
    """Check that two columns or aggregates stand for the same value.

    Every call of a method such as ``total.sum()`` creates another aggregate,
    so aggregates are compared by their function and their column.

    :param item0: the first column or aggregate
    :param item1: the second column or aggregate
    :returns: whether both are the same column, or the same function of the
        same column
    """
    if isinstance(item0, Aggregate) and isinstance(item1, Aggregate):
        return item0.function_name == item1.function_name and item0.column is item1.column

    return item0 is item1


def check_order_by_cols(
    cols0: Sequence[Column | Aggregate] | None,
    cols1: Sequence[Column | Aggregate] | None,
) -> bool:
    """Check that no column or aggregate is used for both sorting directions.

    :param cols0: the columns and the aggregates to sort by in ascending order
    :param cols1: the columns and the aggregates to sort by in descending order
    :returns: whether the two have no column and no aggregate in common
    """
    if not cols0 or not cols1:
        return True

    return not any(is_same_item(col0, col1) for col0 in cols0 for col1 in cols1)
