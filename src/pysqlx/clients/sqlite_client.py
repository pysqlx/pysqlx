"""SQLite client."""

import sqlite3
from collections.abc import Sequence
from datetime import date, datetime, time
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Any, Self
from uuid import UUID

from .._compat import override
from ..exceptions import ConnectionFailedError, InvalidArgumentError
from ..logger import logger
from ..structures import Column, DecimalColumn
from .client import Client

_disk_driver = "disk"
_memory_driver = "memory"

_preferred_drivers: dict[str, tuple[str, ...]] = {
    "sqlite": (
        _disk_driver,
        _memory_driver,
    ),
}

_system_drivers: tuple[str, ...] = (
    _disk_driver,
    _memory_driver,
)


def _convert_parameter(value: Any) -> Any:
    """Convert a value to one which SQLite can store."""
    if isinstance(value, datetime):
        return value.isoformat(" ")

    if isinstance(value, (date, time)):
        return value.isoformat()

    if isinstance(value, Decimal):
        return _get_decimal_text(value)

    if isinstance(value, UUID):
        return str(value)

    return value


def _get_decimal_text(value: Decimal) -> str:
    """Write a decimal number, without the exponent of a large whole number.

    SQLite reads text with an exponent as a floating point number, while it
    keeps whole numbers of up to 18 digits.
    """
    if value.is_finite() and "E+" in str(value) and value.adjusted() < 19:
        return format(value, "f")

    return str(value)


def _is_short_number(value: Decimal) -> bool:
    """Check that a number is one which SQLite surely keeps, without asking it."""
    return len(value.as_tuple().digits) <= 15 and -300 < value.adjusted() < 15


def _get_connection(
    directory_path: str | None,
    driver_name: str,
    database_name: str | None,
) -> sqlite3.Connection:
    if driver_name == _disk_driver:
        if directory_path is None:
            raise InvalidArgumentError(f'directory_path is invalid "{directory_path}"')

        if database_name is None:
            raise InvalidArgumentError(f'database_name is invalid "{database_name}"')

        # The name is part of a file name, and must not lead out of the directory.
        if Path(database_name).name != database_name or database_name in (".", ".."):
            raise InvalidArgumentError(f'database_name is invalid "{database_name}"')

        file_path = str(Path(directory_path) / (database_name + ".db"))
    else:
        file_path = ":memory:"

    logger.info('opening database at "%s"', file_path)

    try:
        conn = sqlite3.connect(file_path, isolation_level=None)

        try:
            conn.execute("PRAGMA foreign_keys = ON")
        except BaseException:
            conn.close()
            raise
    except Exception as e:
        raise ConnectionFailedError("could not open database, check file permissions") from e

    return conn


class SqliteClient(Client):
    """Client for a SQLite database, using the ``sqlite3`` module.

    Dates, times, dates with a time, UUIDs and JSON are stored as text,
    booleans as integers, and decimal numbers as integers or floating point
    numbers. They are converted back when they are read from a column of the
    matching type. Storing a decimal number which SQLite would round raises
    :py:class:`~pysqlx.exceptions.InvalidArgumentError`.

    :param directory_path: the directory of the database file. Without it,
        the database is kept in memory.
    :param dialect_name: the name of the dialect, ``"sqlite"``
    :param driver_name: ``"disk"`` for a database stored in the file
        ``<database_name>.db``, or ``"memory"`` for a database kept in
        memory. By default, ``"disk"`` when a directory is given and
        ``"memory"`` otherwise.
    :param database_name: the name of the database, which the ``"disk"``
        driver needs
    :raises InvalidArgumentError: if an argument is invalid
    :raises ConnectionFailedError: if the database cannot be opened
    """

    @staticmethod
    @override
    def get_client_name() -> str:
        return "SqliteClient"

    @staticmethod
    @override
    def get_dialects_names() -> tuple[str, ...]:
        return tuple(x for x in _preferred_drivers)

    @staticmethod
    @override
    def get_preferred_drivers(dialect_name: str) -> tuple[str, ...]:
        return _preferred_drivers[dialect_name]

    @staticmethod
    @override
    def get_system_drivers() -> Sequence[str]:
        return _system_drivers

    def __init__(
        self,
        directory_path: str | None = None,
        dialect_name: str = "sqlite",
        driver_name: str | None = None,
        database_name: str | None = None,
    ) -> None:
        super().__init__(
            database_name=database_name,
        )

        self._check_dialect(dialect_name)

        if driver_name is None:
            driver_name = _memory_driver if directory_path is None else _disk_driver

        if not self._is_valid_driver(dialect_name, driver_name):
            raise InvalidArgumentError(f'driver_name is invalid "{driver_name}"')

        if driver_name == _disk_driver:
            if directory_path is not None:
                directory_path = str(Path(directory_path).resolve())

            if not self._is_valid_directory_path(directory_path):
                raise InvalidArgumentError(f'directory_path is invalid "{directory_path}"')

        self._set_connection(
            _get_connection(
                directory_path,
                driver_name,
                database_name,
            )
        )
        self._set_dialect(dialect_name)

    @override
    def _convert_parameters(self, parameters: Sequence[Any]) -> Sequence[Any]:
        return [_convert_parameter(value) for value in parameters]

    @override
    def _check_stored_value(self, value: Any, column: Column) -> None:
        if not isinstance(column, DecimalColumn) or not isinstance(value, (Decimal, str)):
            return

        try:
            number = Decimal(value)
        except InvalidOperation:
            # SQLite would store it as text, which cannot be read as a number.
            raise InvalidArgumentError(
                f'value of column "{column.column_name}" is not a number'
            ) from None

        if not number.is_finite() or _is_short_number(number):
            return

        # Whether a longer number is kept depends on its value, so ask SQLite.
        text = value if isinstance(value, str) else _get_decimal_text(value)
        (stored,) = self._connection.execute("SELECT CAST(? AS NUMERIC)", (text,)).fetchone()

        # A column stores a whole number as an integer, which shows more of
        # the digits of the floating point number than a cast does.
        if isinstance(stored, float) and stored.is_integer() and abs(stored) < 2**63:
            stored = int(stored)

        if Decimal(str(stored)) != number:
            raise InvalidArgumentError(
                f'value of column "{column.column_name}" has more digits than SQLite can store'
            )

    @override
    def _begin_transaction(self) -> None:
        self._connection.execute("BEGIN")

    def backup_to(self, other: Self) -> None:
        """Copy the database to the database of another client.

        :param other: the client of the database to copy to
        """
        self._connection.backup(other._connection)
