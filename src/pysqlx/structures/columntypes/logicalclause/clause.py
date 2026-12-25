"""Base class of the logical clauses."""

from __future__ import annotations

import copy
from abc import ABC, abstractmethod
from collections.abc import Sequence
from typing import TYPE_CHECKING, Any, NoReturn

if TYPE_CHECKING:
    from ..column import Column


class Clause(ABC):
    """Base class of the logical clauses.

    Clauses are combined with ``&`` and ``|`` and negated with ``~``. Python's
    ``and``, ``or`` and ``not``, and comparisons such as ``1 < column < 5``,
    would drop a clause, so they raise ``TypeError``.
    """

    def __init__(self) -> None:
        super().__init__()

    def __bool__(self) -> NoReturn:
        raise TypeError(
            "a condition is neither true nor false: combine conditions with &, | and ~ "
            "instead of and, or and not, and write 1 < column < 5 as two conditions"
        )

    def __and__(self, other: Clause) -> Clause:
        from .and_ import And

        return And(clause0=self, clause1=other)

    def __or__(self, other: Clause) -> Clause:
        from .or_ import Or

        return Or(clause0=self, clause1=other)

    def __invert__(self) -> Clause:
        return self.get_not_clause()

    @abstractmethod
    def get_not_clause(self) -> Clause:
        """Create the negation of the clause.

        :returns: a clause which holds when this one does not. As in SQL,
            neither holds when the value which is compared is null.
        """

    def get_columns(self) -> list[Column]:
        """Find the columns which the clause uses.

        They include the columns of the aggregates, of the values and of the
        clauses which this one combines.

        :returns: the columns, with repetitions
        """
        from ..aggregate import Aggregate
        from ..column import Column

        columns: list[Column] = []

        # The operands of a clause are its attributes. The values of a list
        # are kept in a tuple.
        for operand in vars(self).values():
            for item in operand if isinstance(operand, tuple) else (operand,):
                if isinstance(item, Clause):
                    columns += item.get_columns()
                elif isinstance(item, Column):
                    columns.append(item)
                elif isinstance(item, Aggregate) and item.column is not None:
                    columns.append(item.column)

        return columns

    def replace_columns(self, columns: Sequence[Column], new_columns: Sequence[Column]) -> Clause:
        """Create a copy of the clause which uses other columns.

        :param columns: the columns to replace
        :param new_columns: the columns to use instead, in the same order
        :returns: the copy, in which any other column is kept
        """
        from ..aggregate import Aggregate
        from ..column import Column

        def replace(item: Any) -> Any:
            if isinstance(item, tuple):
                return tuple(replace(val) for val in item)

            if isinstance(item, Clause):
                return item.replace_columns(columns, new_columns)

            if isinstance(item, Aggregate) and item.column is not None:
                return Aggregate(function_name=item.function_name, column=replace(item.column))

            if isinstance(item, Column):
                for column, new_column in zip(columns, new_columns, strict=True):
                    if column is item:
                        return new_column

            return item

        clause = copy.copy(self)
        vars(clause).update({key: replace(val) for key, val in vars(self).items()})

        return clause
