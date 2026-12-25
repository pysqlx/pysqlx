"""Microsoft SQL Server dialect."""

from datetime import datetime
from typing import Any, cast

from .._compat import override
from ..exceptions import InvalidArgumentError
from ..queries import Drop, Exists, Reflect
from ..structures import (
    BinaryColumn,
    BooleanColumn,
    CharStringColumn,
    Database,
    DateColumn,
    DatetimeColumn,
    DecimalColumn,
    FloatColumn,
    Index,
    IntegerColumn,
    JsonColumn,
    Schema,
    Table,
    TextColumn,
    TimeColumn,
    UuidColumn,
)
from .dialect import Dialect

_int_name_dict = {
    1: "tinyint",
    2: "smallint",
    4: "int",
    8: "bigint",
}


class MsSql(Dialect):
    """Dialect of Microsoft SQL Server."""

    def __init__(self) -> None:
        super().__init__(dialect_name="mssql")

    @override
    def quote_identifier(self, name: str) -> str:
        return "[" + name.replace("]", "]]") + "]"

    @override
    def get_table_qualifier(self, table: Table) -> str:
        q_ar = []

        if table.database:
            q_ar.append(self.quote_identifier(table.database.database_name))

        if table.schema:
            q_ar.append(self.quote_identifier(table.schema.schema_name))
        elif table.database:
            # Nothing between the points stands for the default schema.
            q_ar.append("")

        q_ar.append(self.quote_identifier(table.table_name))

        return ".".join(q_ar)

    def _get_catalog(self, table: Table) -> str:
        """Get what comes before the views which describe the database of a table."""
        if table.database:
            return self.quote_identifier(table.database.database_name) + "."

        return ""

    @override
    def get_literal_string(self, val: object) -> str:
        literal = super().get_literal_string(val)

        # Without the prefix, the characters which the code page of the
        # database lacks are lost.
        if isinstance(val, str) and not val.isascii():
            return "N" + literal

        return literal

    @override
    def _get_datetime_string(self, val: datetime) -> str:
        # The type datetime, which tables of other programs use, takes no more
        # than milliseconds.
        return val.isoformat(timespec="microseconds" if val.microsecond % 1000 else "milliseconds")

    @override
    def _get_binary_string(self, val: bytes) -> str:
        return "0x" + val.hex()

    @override
    def _get_identity_string(self) -> str:
        return "IDENTITY(1, 1)"

    @override
    def get_BinaryColumn_declaration(self, column: BinaryColumn) -> str:
        return self._get_declaration_string(column, type_string="varbinary(max)")

    @override
    def get_BooleanColumn_declaration(self, column: BooleanColumn) -> str:
        return self._get_declaration_string(column, type_string="bit")

    @override
    def get_CharStringColumn_declaration(self, column: CharStringColumn) -> str:
        # The largest sizes which the types can be given.
        if column.is_unicode and column.size > 4000:
            return self._get_declaration_string(column, "nvarchar(max)")

        if column.size > 8000:
            return self._get_declaration_string(column, "varchar(max)")

        type_string = ""

        if column.is_unicode:
            type_string += "n"

        if not column.is_fixed:
            type_string += "var"

        type_string += f"char({column.size})"

        return self._get_declaration_string(column, type_string)

    @override
    def get_DateColumn_declaration(self, column: DateColumn) -> str:
        return self._get_declaration_string(column, type_string="date")

    @override
    def get_DatetimeColumn_declaration(self, column: DatetimeColumn) -> str:
        return self._get_declaration_string(column, type_string="datetime2")

    @override
    def get_DecimalColumn_declaration(self, column: DecimalColumn) -> str:
        return self._get_declaration_string(
            column, type_string=f"decimal({column.precision}, {column.scale})"
        )

    @override
    def get_FloatColumn_declaration(self, column: FloatColumn) -> str:
        return self._get_declaration_string(
            column, type_string=f"float({53 if column.is_double else 24})"
        )

    @override
    def get_IntegerColumn_declaration(self, column: IntegerColumn) -> str:
        return self._get_declaration_string(column, type_string=_int_name_dict[column.n_bytes])

    @override
    def get_TextColumn_declaration(self, column: TextColumn) -> str:
        type_string = ""

        if column.is_unicode:
            type_string += "n"

        type_string += "varchar(max)"

        return self._get_declaration_string(column, type_string)

    @override
    def get_TimeColumn_declaration(self, column: TimeColumn) -> str:
        return self._get_declaration_string(column, type_string="time")

    @override
    def get_UuidColumn_declaration(self, column: UuidColumn) -> str:
        return self._get_declaration_string(column, type_string="uniqueidentifier")

    @override
    def get_JsonColumn_declaration(self, column: JsonColumn) -> str:
        # JSON is stored as text, whose upper and lower case letters differ.
        return self._get_declaration_string(
            column, type_string="nvarchar(max) COLLATE Latin1_General_BIN2"
        )

    @override
    def get_Drop_index_string(self, query: Drop, parameters: list[Any] | None = None) -> str:
        index = cast(Index, query.structure)

        name = self.quote_identifier(index.index_name)
        scope = self.get_table_qualifier(index.table)
        return f"DROP INDEX {name} ON {scope}"

    @override
    def get_Exists_database_string(self, query: Exists, parameters: list[Any] | None = None) -> str:
        database = cast(Database, query.structure)

        return f"""if exists (
    SELECT name FROM master.sys.databases
    WHERE name={self.get_literal_string(database.database_name)})
    SELECT 1 AS result;
else
    SELECT 0 AS result;"""

    @override
    def get_Exists_schema_string(self, query: Exists, parameters: list[Any] | None = None) -> str:
        schema = cast(Schema, query.structure)

        return f"""if exists (
    SELECT SCHEMA_NAME FROM INFORMATION_SCHEMA.SCHEMATA
    WHERE SCHEMA_NAME={self.get_literal_string(schema.schema_name)})
    SELECT 1 AS result;
else
    SELECT 0 AS result;"""

    @override
    def get_Exists_table_string(self, query: Exists, parameters: list[Any] | None = None) -> str:
        table = cast(Table, query.structure)

        return f"""if exists (
    SELECT 1 FROM {self._get_catalog(table)}INFORMATION_SCHEMA.TABLES
    WHERE TABLE_TYPE='BASE TABLE'
    AND TABLE_NAME={self.get_literal_string(table.table_name)}
    AND TABLE_SCHEMA={self._get_schema_string(table)})
    SELECT 1 AS result;
else
    SELECT 0 AS result;"""

    def _get_schema_string(self, table: Table) -> str:
        """Get the SQL of the name of the schema of a table, by default that of the user."""
        if table.schema:
            return self.get_literal_string(table.schema.schema_name)

        return "SCHEMA_NAME()"

    @override
    def get_Exists_index_string(self, query: Exists, parameters: list[Any] | None = None) -> str:
        index = cast(Index, query.structure)

        return f"""if exists (
    SELECT 1 FROM {self._get_catalog(index.table)}sys.indexes
    WHERE name={self.get_literal_string(index.index_name)}
    AND object_id=OBJECT_ID({self.get_literal_string(self.get_table_qualifier(index.table))}))
    SELECT 1 AS result;
else
    SELECT 0 AS result;"""

    @override
    def _get_limit_strings(
        self,
        limit: int | None,
        offset: int | None,
        is_ordered: bool,
    ) -> tuple[str, str]:
        if offset is None or limit == 0:
            # An offset cannot be followed by a limit of 0.
            return ("" if limit is None else f"TOP ({limit})"), ""

        if not is_ordered:
            raise InvalidArgumentError("SQL Server needs ascend_by or descend_by to use offset")

        suffix = f"OFFSET {offset} ROWS"

        if limit is not None:
            suffix += f" FETCH NEXT {limit} ROWS ONLY"

        return "", suffix

    @override
    def get_Reflect_table_string(self, query: Reflect, parameters: list[Any] | None = None) -> str:
        table = query.table
        catalog = self._get_catalog(table)
        name = self.get_literal_string(self.get_table_qualifier(table))

        return self._get_information_schema_string(
            table,
            schema_string=self._get_schema_string(table),
            identity_string=(
                f"(SELECT COUNT(*) FROM {catalog}sys.identity_columns i"
                f" WHERE i.object_id = OBJECT_ID({name}) AND i.name = c.COLUMN_NAME)"
            ),
            catalog=catalog,
        )

    @override
    def _get_reflected_type(
        self,
        data_type: str,
        size: int | None,
        precision: int | None,
        column_type: str | None,
    ) -> dict[str, Any]:
        if data_type in ("varchar", "nvarchar", "char", "nchar"):
            is_unicode = data_type.startswith("n")

            # A size of -1 stands for "max".
            if size is None or size < 0:
                return {"kind": "text", "is_unicode": is_unicode}

            return {
                "kind": "char",
                "is_unicode": is_unicode,
                "is_fixed": not data_type.endswith("varchar"),
                "size": size,
            }

        if data_type in ("text", "ntext"):
            return {"kind": "text", "is_unicode": data_type == "ntext"}

        if data_type in ("tinyint", "smallint", "int", "bigint"):
            return {
                "kind": "integer",
                "n_bytes": {"tinyint": 1, "smallint": 2, "int": 4, "bigint": 8}[data_type],
            }

        if data_type in ("float", "real"):
            return {"kind": "float", "is_double": data_type == "float" and (precision or 53) > 24}

        if data_type in ("datetime", "datetime2", "smalldatetime"):
            return {"kind": "datetime"}

        if data_type == "date":
            return {"kind": "date"}

        if data_type == "time":
            return {"kind": "time"}

        if data_type == "uniqueidentifier":
            return {"kind": "uuid"}

        if data_type == "bit":
            return {"kind": "boolean"}

        if data_type in ("decimal", "numeric"):
            return {"kind": "decimal", "precision": precision}

        if data_type in ("varbinary", "binary", "image"):
            return {"kind": "binary"}

        return super()._get_reflected_type(data_type, size, precision, column_type)

    @override
    def get_foreign_keys_string(self, table: Table) -> str:
        name = self.get_literal_string(self.get_table_qualifier(table))
        catalog = self._get_catalog(table)

        return f"""SELECT fk.name, pc.name,
CASE WHEN rt.schema_id = pt.schema_id THEN NULL ELSE rs.name END,
rt.name, rc.name
FROM {catalog}sys.foreign_keys fk
JOIN {catalog}sys.foreign_key_columns fkc ON fkc.constraint_object_id = fk.object_id
JOIN {catalog}sys.tables pt ON pt.object_id = fk.parent_object_id
JOIN {catalog}sys.columns pc ON pc.object_id = fkc.parent_object_id
AND pc.column_id = fkc.parent_column_id
JOIN {catalog}sys.tables rt ON rt.object_id = fkc.referenced_object_id
JOIN {catalog}sys.columns rc ON rc.object_id = fkc.referenced_object_id
AND rc.column_id = fkc.referenced_column_id
JOIN {catalog}sys.schemas rs ON rs.schema_id = rt.schema_id
WHERE fk.parent_object_id = OBJECT_ID({name})
ORDER BY fk.name, fkc.constraint_column_id"""

    @override
    def get_indexes_string(self, table: Table) -> str:
        name = self.get_literal_string(self.get_table_qualifier(table))
        catalog = self._get_catalog(table)

        # The types 1 and 2 are clustered and nonclustered. The key ordinal of
        # a column which is only included in the index is 0.
        return f"""SELECT i.name, c.name, i.is_unique
FROM {catalog}sys.indexes i
JOIN {catalog}sys.index_columns ic ON ic.object_id = i.object_id AND ic.index_id = i.index_id
JOIN {catalog}sys.columns c ON c.object_id = ic.object_id AND c.column_id = ic.column_id
WHERE i.object_id = OBJECT_ID({name}) AND i.type IN (1, 2)
AND i.is_primary_key = 0 AND i.has_filter = 0
AND i.is_disabled = 0 AND i.is_hypothetical = 0 AND ic.key_ordinal > 0
ORDER BY i.name, ic.key_ordinal"""
