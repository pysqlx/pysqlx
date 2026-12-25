"""JSON column."""

from __future__ import annotations

from collections.abc import Iterable
from typing import TYPE_CHECKING, Any

from ..._compat import override
from .aggregate import Aggregate
from .column import Column
from .json_value import JsonValue
from .logicalclause import Clause, Equal, InList, NotEqual, NotInList

if TYPE_CHECKING:
    from ..table import Table


def _get_operand(value: Any) -> Any:
    """Mark a value as JSON, unless it is null or already means something in SQL."""
    if value is None or isinstance(value, (Aggregate, Clause, Column, JsonValue)):
        return value

    return JsonValue(value)


class JsonColumn(Column):
    """Column which holds JSON documents.

    Its values are dictionaries, lists, strings, numbers and booleans.
    ``None`` stands for a null value of the database. The values which
    ``==``, ``!=``, :py:meth:`is_in_list` and :py:meth:`is_not_in_list`
    compare the column with are written as JSON.

    :param column_name: the name of the column
    :param table: the table which the column belongs to
    :param default_value: the default value of the column, if any
    :param is_primary_key: whether the column is part of the primary key
    :param is_required: whether the column rejects null values
    """

    def __init__(
        self,
        column_name: str,
        table: Table,
        default_value: Any,
        is_primary_key: bool,
        is_required: bool,
    ) -> None:
        super().__init__(
            column_name=column_name,
            table=table,
            default_value=default_value,
            is_identity=False,
            is_primary_key=is_primary_key,
            is_required=is_required,
        )

    __hash__ = Column.__hash__

    @override
    def __eq__(self, other: object) -> Equal:  # type: ignore[override]
        return super().__eq__(_get_operand(other))

    @override
    def __ne__(self, other: object) -> NotEqual:  # type: ignore[override]
        return super().__ne__(_get_operand(other))

    @override
    def is_in_list(self, val_list: Iterable[Any]) -> InList:
        return super().is_in_list([_get_operand(value) for value in val_list])

    @override
    def is_not_in_list(self, val_list: Iterable[Any]) -> NotInList:
        return super().is_not_in_list([_get_operand(value) for value in val_list])
