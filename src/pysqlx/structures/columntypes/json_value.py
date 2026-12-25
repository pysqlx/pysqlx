"""JSON value."""

import json
from typing import Any

from ..._compat import override
from ...exceptions import InvalidArgumentError


class JsonValue:
    """Value of a JSON column, as the text which is sent to the database.

    The text has no spaces and its keys are sorted, so that equal values have
    the same text, which is what the databases without a type for JSON
    compare.

    :param value: a dictionary with strings as its keys, a list, a string, a
        number, a boolean or ``None``
    :raises InvalidArgumentError: if the value cannot be written as JSON
    """

    def __init__(self, value: Any) -> None:
        try:
            self.__text = json.dumps(
                value,
                allow_nan=False,
                ensure_ascii=False,
                separators=(",", ":"),
                sort_keys=True,
            )
        except (TypeError, ValueError) as e:
            raise InvalidArgumentError(f"value cannot be written as JSON: {e}") from e

    @property
    def text(self) -> str:
        """The value written as JSON."""
        return self.__text

    @override
    def __repr__(self) -> str:
        return f"JsonValue({self.__text})"
