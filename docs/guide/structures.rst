Tables and Columns
==================

Structures describe what is in a database: databases, schemas, tables,
columns and indexes. Describing a structure does not touch the database; pass
it to a query to create it, read from it or drop it.

Tables
------

.. code-block:: python

    from pysqlx import Table

    orders = Table(table_name="orders")

A table can be placed in a schema and in a database:

.. code-block:: python

    from pysqlx import Database, Schema, Table

    orders = Table(
        table_name="orders",
        database=Database(database_name="shop"),
        schema=Schema(schema_name="sales"),
    )

How the table is then named depends on the database:
``[shop].[sales].[orders]`` on SQL Server, ``"sales"."orders"`` on
PostgreSQL, and ```shop`.`orders``` on MySQL. SQLite ignores both.

Names are quoted in the SQL, so they may contain spaces and reserved words.

Columns
-------

Columns are added with the ``append_*_column`` methods of the table, in the
order in which they appear in the table. Each method returns the new column.

.. list-table::
   :header-rows: 1
   :widths: 36 28 36

   * - Method
     - Holds
     - Specific arguments
   * - ``append_char_string_column()``
     - strings of a limited size
     - ``size`` (255), ``is_unicode``, ``is_fixed``
   * - ``append_text_column()``
     - text of unlimited size
     - ``is_unicode``
   * - ``append_integer_column()``
     - integers
     - ``n_bytes`` (1, 2, 4 or 8), ``is_identity``
   * - ``append_float_column()``
     - floating point numbers
     - ``is_double`` (true by default)
   * - ``append_decimal_column()``
     - :py:class:`~decimal.Decimal` numbers
     - ``precision`` (18), ``scale`` (2)
   * - ``append_boolean_column()``
     - booleans
     -
   * - ``append_datetime_column()``
     - :py:class:`~datetime.datetime` values
     -
   * - ``append_date_column()``
     - :py:class:`~datetime.date` values
     -
   * - ``append_time_column()``
     - :py:class:`~datetime.time` values
     -
   * - ``append_uuid_column()``
     - :py:class:`~uuid.UUID` values
     -
   * - ``append_json_column()``
     - JSON: dictionaries, lists, strings, numbers and booleans
     -
   * - ``append_binary_column()``
     - :py:class:`bytes` of unlimited size
     -

All of them take the name of the column and these optional arguments:

* ``default_value``, the default value of the column
* ``is_primary_key``, whether the column is part of the primary key
* ``is_required``, whether the column rejects null values

An identity column gets its values from the database, so it cannot have a
default value. Identity and primary key columns always reject null values.
With SQLite, an identity column must be the only primary key of its table.

The names of the columns of a table must differ.

A default value is written into the SQL as it is, so a string needs its own
quotes: ``default_value="'new'"``.

.. code-block:: python

    order_id = orders.append_integer_column(
        column_name="id",
        is_identity=True,
        is_primary_key=True,
    )
    customer_id = orders.append_integer_column(column_name="customer_id")
    total = orders.append_decimal_column(column_name="total", precision=10, scale=2)

The columns of a table are available as ``orders.columns``.

JSON
~~~~

The values of a JSON column are ordinary Python values, which are written as
JSON when they are stored and read back as what they were:

.. code-block:: python

    settings = Table(table_name="settings")
    user = settings.append_integer_column(column_name="user", is_primary_key=True)
    options = settings.append_json_column(column_name="options")

    client.create(settings).execute()
    client.insert(settings).execute(parameters=(1, {"theme": "dark", "sizes": [1, 2]}))

    print(client.select(settings, condition=options == {"sizes": [1, 2], "theme": "dark"}).execute())
    # ((1, {'sizes': [1, 2], 'theme': 'dark'}),)

``None`` is a null value of the database, not the ``null`` of JSON, which can
only be used inside a dictionary or a list. A value which JSON cannot hold,
such as a set or a date, raises
:py:class:`~pysqlx.exceptions.InvalidArgumentError`.

A JSON column can be compared with a whole value, using ``==``, ``!=``,
``is_in_list()`` and ``is_not_in_list()``. The order of the keys does not
matter. Other conditions depend on the database.

On MySQL, the default value of a JSON column needs parentheses:
``default_value="('{}')"``. The other databases accept them too.

Foreign keys
------------

A foreign key makes columns of a table refer to the rows of another table.
The database then rejects a row which refers to a row that does not exist.
It takes effect when the table is created.

.. code-block:: python

    customers = Table(table_name="customers")
    customer_key = customers.append_integer_column(column_name="id", is_primary_key=True)

    orders.append_foreign_key(columns=[customer_id], reference_columns=[customer_key])

    client.create(customers).execute()
    client.create(orders).execute()

Indexes
-------

An index speeds up looking rows up by the values of its columns. It is
created, looked for and dropped like a table. A unique index also rejects
rows with the same values in its columns.

.. code-block:: python

    from pysqlx import Index

    index = Index(index_name="orders_by_customer", table=orders, columns=[customer_id])

    client.create(index).execute()

    print(client.exists(index).execute())
    # True

``client.drop(index).execute()`` removes it again.

Reading a table from the database
---------------------------------

To work with a table which exists already, read its columns from the database
instead of describing them:

.. code-block:: python

    orders = client.reflect("orders").execute()

    print([(type(col).__name__, col.column_name) for col in orders.columns])
    # [('IntegerColumn', 'id'), ('IntegerColumn', 'customer_id'), ...]

    order_id, customer_id = orders.columns[:2]

    rows = client.select(orders, condition=customer_id == 1).execute()

The foreign keys of the table are read as well, together with the columns of
the tables they refer to:

.. code-block:: python

    foreign_key = orders.foreign_keys[0]

    print(foreign_key.reference_table.table_name)
    # customers

The indexes of the table are read too, except the one of the primary key.
Reading a table and creating it elsewhere does not create its indexes: create
each of them after the table.

.. code-block:: python

    for index in orders.indexes:
        print(index.index_name, [col.column_name for col in index.columns], index.is_unique)
    # orders_by_customer ['customer_id'] False

An index is only read if :py:class:`~pysqlx.structures.Index` can describe it:

* An index on an expression, on the first characters of a column, or on some
  of the rows only is left out, and so are special kinds, such as full-text
  and spatial indexes, the indexes of PostgreSQL which are not B-trees, and
  the columnstore indexes of SQL Server.
* The sort direction of the columns, and columns which an index only includes,
  are not kept.
* The index of a ``UNIQUE`` constraint is read like a unique index. Most
  databases do not allow to drop it on its own.
  SQLite names it ``sqlite_autoindex_...``, which is reserved: give an index
  of its columns another name to create it elsewhere.
* MySQL creates an index for a foreign key, which is read as well.

``is_unicode`` tells whether a column can hold Unicode characters, which is
not always the value the column was described with:

* SQLite and SQL Server have different types, such as ``nvarchar`` and
  ``varchar``, so the value of a string column is kept. SQLite has a single
  type for text of unlimited size, which is read as not Unicode.
* MySQL has one type and a character set for each column. The value is true
  for the character sets of Unicode, such as ``utf8mb4``, which is the default.
* PostgreSQL has one type and an encoding for the whole database. The value is
  true for every column of a database whose encoding is UTF-8, the default.

Two types are stored as text where the database has no type of its own, so
``reflect()`` reads their columns as something else, whose values are strings:

* a UUID column on MySQL is a ``char(36)``, and read as a character string
  column of size 36
* a JSON column on SQL Server is an ``nvarchar(max)``, and read as a Unicode
  text column. The same holds for MariaDB, where ``json`` is another name for
  ``longtext``.

Some columns are read as the closest type which the package has:

* A decimal column without a precision, which PostgreSQL and SQLite allow, is
  read with a precision of 38 and a scale of 18.
* An unsigned integer column of MySQL is read as an integer of the next larger
  size, which holds all of its values, except ``bigint unsigned``, which has
  no larger one.
* A ``serial`` column of PostgreSQL is read as an identity column.

A foreign key which refers to a table that does not exist, which SQLite
accepts, is left out with a warning in the :doc:`log <logging>`.

A column whose type the package does not know raises
:py:class:`~pysqlx.exceptions.UnsupportedOperationError`.

Databases and schemas
---------------------

On a database server, databases and schemas can be created, dropped and
looked for like tables:

.. code-block:: python

    from pysqlx import Database, Schema

    shop = Database(database_name="shop")

    if not client.exists(shop).execute():
        client.create(shop).execute()

    client.create(Schema(schema_name="sales")).execute()

With SQLite these queries raise
:py:class:`~pysqlx.exceptions.UnsupportedOperationError`.
