"""Update query."""

from __future__ import annotations

from collections.abc import Sequence
from typing import TYPE_CHECKING, Any

from .._compat import override
from ..exceptions import InvalidArgumentError
from ..structures import Clause, Column, Table
from .query import Query
from .utility import check_clause, check_cols

if TYPE_CHECKING:
    from ..clients.client import Client


class Update(Query):
    """Query which changes the rows of a table which satisfy a condition.

    The new values of the columns are given when the query is executed.

    :param client: the client which executes the query
    :param table: the table to change rows of
    :param columns: the columns to change. All columns of the table by
        default.
    :param condition: the condition which the changed rows satisfy
    :raises InvalidArgumentError: if the columns are empty or invalid, or if the
        condition is invalid
    """

    def __init__(
        self,
        client: Client,
        table: Table,
        columns: Sequence[Column] | None,
        condition: Clause,
    ) -> None:
        super().__init__(client=client)

        if columns is None:
            columns = table.columns

        if len(columns) < 1:
            raise InvalidArgumentError("empty columns")

        if not check_cols(columns, table.columns):
            raise InvalidArgumentError("invalid columns")

        check_clause(condition, table.columns, "condition")

        self.__table = table
        self.__columns = tuple(columns)
        self.__condition = condition

    @property
    def table(self) -> Table:
        """Table to change rows of."""
        return self.__table

    @property
    def columns(self) -> Sequence[Column]:
        """Columns to change."""
        return self.__columns

    @property
    def condition(self) -> Clause:
        """Condition which the changed rows satisfy."""
        return self.__condition

    @override
    def execute(self, parameters: Sequence[Any] | None = None) -> None:
        super().execute(parameters)

    @override
    def execute_many(self, parameters_list: Sequence[Sequence[Any]]) -> None:
        super().execute_many(parameters_list)
