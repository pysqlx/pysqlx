Changelog
=========

All notable changes to ``pysqlx``, most recent first.

Unreleased
----------

Added
~~~~~

* ``is_not_between()``, ``is_not_in_list()`` and ``is_not_like()`` on
  columns, and ``is_not_between()`` on aggregates. They are the same as
  negating ``is_between()``, ``is_in_list()`` and ``is_like()`` with ``~``.
* ``ascend_by`` and ``descend_by`` of a select query accept aggregates, to
  sort groups of rows, for example the customers by the sum of their orders.
* ``append_time_column()``, a column which holds
  :py:class:`~datetime.time` values.
* ``append_uuid_column()``, a column which holds :py:class:`~uuid.UUID`
  values.
* ``append_json_column()``, a column which holds JSON, given and read as
  dictionaries, lists, strings, numbers and booleans.
* ``reflect()`` reads columns of these types.
* ``Column.get_operand()``, which converts a value that a column is compared
  with. A JSON column writes it as JSON.
* A figure in the README.
* ``Clause.get_columns()``, the columns which a clause uses, and
  ``Clause.replace_columns()``, a copy of a clause which uses other columns.
* ``reflect()`` reads the indexes of a table, into ``Table.indexes``. The
  indexes which the package cannot describe, such as those on an expression,
  are left out. ``Table.append_index()`` adds one by hand.

Changed
~~~~~~~

* ``reflect()`` sets ``is_unicode`` on PostgreSQL and MySQL, where it was
  always false. It is true if the encoding of the database, or the character
  set of the column on MySQL, is one of Unicode.
* With SQLite, storing a decimal number which has more digits than SQLite can
  keep raises ``InvalidArgumentError``. It was rounded without an error.
* Using a condition with ``and``, ``or``, ``not``, ``in`` or in a chained
  comparison raises ``TypeError``. One of the conditions was dropped without
  an error, so a query could read, change or delete the wrong rows. Use ``&``,
  ``|`` and ``~``.
* ``column == None`` and ``column != None`` look for null values, and so does a
  ``None`` in ``is_in_list()`` and ``is_not_in_list()``. They held for no row.
* ``Column.table`` is the table itself instead of a proxy, and raises
  ``InvalidArgumentError`` if no variable holds the table any more.
* A table refuses a column which was made for another table, and a second
  column of the same name. A foreign key refuses reference columns of
  different tables.
* A primary key can have a default value.
* A query keeps the columns which the table had when it was created. Selecting
  from a table without columns, or updating with an empty list of columns,
  raises ``InvalidArgumentError``.
* Tables are created with ``datetime(6)`` on MySQL and ``datetime2`` on SQL
  Server, which keep the microseconds. ``datetime`` rounded them.
* With SQLite, text which is not a number is refused by a decimal column. It
  was stored and could not be read.
* ``reflect()`` reads a decimal column without a precision as (38, 18) instead
  of (18, 0), unsigned integers of MySQL as the next larger size, and
  ``serial`` columns of PostgreSQL as identity columns.
* The sorting of a select query inside a union is left out, because it has no
  effect there and SQL Server rejects it. With a limit it is kept.

Fixed
~~~~~

* ``get_query_string()`` shows the microseconds of a date and time with
  SQLite, PostgreSQL and MySQL, as in the value which is executed.
* With SQLite, a large whole :py:class:`~decimal.Decimal` which Python writes
  with an exponent, such as ``4.44945277768525E+17``, is stored exactly.
* The guide describes how SQLite stores decimal numbers. It said that they
  are stored as text.
* The ``condition`` of a union applies to the rows of every table, not only
  to those of the last one. It uses the columns read from the first table,
  like the sorting, and they stand for the columns at the same positions of
  the other tables. A condition on the columns of another table, which only
  worked for the last one, raises ``InvalidArgumentError``: give it to the
  select query of that table. So does a ``columns_list`` with different
  numbers of columns.
* ``is_in_list()`` without a value holds for no row and ``is_not_in_list()``
  for every row. Both wrote SQL which the databases reject.
* The values of ``is_in_list()`` and ``is_not_in_list()`` can be an iterator,
  such as a generator. It was empty when the SQL was written a second time.
* A ``condition``, a ``having`` or the condition of a join which uses a
  column of a table that is not part of the query raises
  ``InvalidArgumentError`` when the query is created. It failed in the
  database. So does one which is not a clause, or which uses a column whose
  table no variable holds any more.
* On SQL Server, a Unicode character column of more than 4000 characters is
  created as ``nvarchar(max)``. The database rejected its size.
* On SQL Server, ``exists()`` looks for a table in its schema, or in the
  default schema of the user when it has none, instead of in every schema.
* On PostgreSQL, ``reflect()`` no longer mixes up foreign keys of different
  tables which have the same name.
* On PostgreSQL, dropping an index uses the schema of its table. It could drop
  an index of the same name of another table.
* On PostgreSQL, ``reflect()`` finds the primary key for a user who can only
  read the table.
* On MySQL, ``reflect()`` keeps the quotes of default values, so that the table
  can be created again.
* ``reflect()`` keeps the default value of a primary key.
* When a commit fails, the transaction is rolled back. The client said that no
  transaction was open while the database still had one, and later changes
  were lost.
* An error inside ``transaction()`` is raised even if the block has already
  ended the transaction.
* ``execute_many()`` accepts an empty list.
* With SQLite, names can contain a ``]``, an identity column which is not the
  only primary key raises ``InvalidArgumentError`` instead of an error of the
  database, and a foreign key to a missing table no longer makes
  ``reflect()`` fail.
* On SQL Server, strings with characters outside ASCII are shown and written
  as defaults with the prefix ``N``, the database of a table is used
  everywhere, a character column of more than 8000 characters is created as
  ``varchar(max)``, a limit of 0 works with an offset, and catalogs are found
  in databases with a case-sensitive collation.
* An unknown name of a library or a dialect raises ``InvalidArgumentError``
  instead of ``KeyError``.

3.0.0 (2026-11-25)
------------------

This version renames parts of the interface, so that the names say what they
stand for. The old names were removed, without a period in which both work.
To update code written for version 2, apply the table below.

Renamed
~~~~~~~

.. list-table::
   :header-rows: 1
   :widths: 50 50

   * - Version 2
     - Now
   * - ``client.is_exists(structure)``, ``IsExists``
     - ``client.exists(structure)``, ``Exists``
   * - ``client.get_length(table)``, ``GetLength``
     - ``client.count_rows(table)``, ``CountRows``
   * - ``is_prevent_null``, in the columns and in ``append_*_column()``
     - ``is_required``
   * - ``execute(param_tuple=...)``
     - ``execute(parameters=...)``
   * - ``execute_many(param_tuple_list=...)``
     - ``execute_many(parameters_list=...)``
   * - ``select(..., top=...)``, ``Select.top``
     - ``select(..., limit=...)``, ``Select.limit``
   * - ``structure``, the argument and the property of the queries which act
       on a table
     - ``table``. ``create()``, ``drop()`` and ``exists()`` keep
       ``structure``.
   * - ``union(structure_list=...)``
     - ``union(table_list=...)``
   * - ``ClientFactory.get_sqlite3_client()``, ``SqliteThree``
     - ``ClientFactory.get_sqlite_client()``, ``SqliteClient``
   * - ``ClientFactory.get_psycopg_client()``, ``Psycopg``
     - ``ClientFactory.get_postgresql_client()``, ``PostgreSqlClient``
   * - ``ClientFactory.get_pymysql_client()``, ``Pymysql``
     - ``ClientFactory.get_mysql_client()``, ``MySqlClient``
   * - ``ClientFactory.get_pyodbc_client()``, ``Pyodbc``
     - ``ClientFactory.get_sql_server_client()``, ``SqlServerClient``
   * - ``IClient``, ``IDialect``
     - ``Client``, ``Dialect``

The modules were renamed after their classes, for example
``pysqlx.clients.sqlite_client``. The names of the providers, such as
``"sqlite3"`` and ``"pyodbc"``, and of the dialects did not change.

Added
~~~~~

* ``having`` in select queries, a condition on aggregates which keeps some
  of the groups of rows. Aggregates can be compared with values like
  columns.
* ``Table.alias()``, which gives a second reference to a table, to join a
  table to itself.
* ``reflect()`` reads the foreign keys of a table, with the columns of the
  tables they refer to.
* ``ForeignKey.reference_table``.

Fixed
~~~~~

* A foreign key keeps the table it refers to. Creating a table could fail
  when the table referred to was no longer held by a variable.

2.1.0 (2026-11-25)
------------------

Security
~~~~~~~~

* The values of the connection string of the SQL Server client are escaped.
  A server address, a username, a password or an option which contained
  ``;`` could add attributes to the connection string.
* The name of a SQLite database on disk can no longer lead out of its
  directory, as ``"../other"`` did.
* The SQL Server client no longer logs its connection string, which could
  hold secrets given as ``connection_options``.

Added
~~~~~

* ``connection_options`` for the PostgreSQL and MySQL clients, for example
  to require an encrypted connection.
* ``Index`` and ``Join`` can be imported from ``pysqlx``.
* A page about :doc:`security </guide/security>`, and a security policy.

Changed
~~~~~~~

* Python 3.11 is supported. Version 2.0.0 required Python 3.12.
* The logger of the package has a ``NullHandler``, and formats its messages
  only when they are recorded.
* A failed connection raises ``ConnectionFailedError`` with the same message
  for every client.

2.0.0 (2026-11-25)
------------------

This version changes the project layout and toolchain, makes the queries safe
to use with any value, and adds databases and features. Code which only uses
the names exported by the packages, such as ``from pysqlx import Table`` or
``from pysqlx.clients import ClientFactory``, keeps working on a supported
version of Python, except where noted under "Changed".

Security
~~~~~~~~

* The values of the conditions are passed to the database as parameters.
  They used to be written into the SQL without escaping, so a value with a
  quote broke the statement and a value chosen by someone else could change
  it. ``get_query_string()`` still writes the values into the SQL, for
  reading, and now escapes them.

Added
~~~~~

* PostgreSQL, with ``ClientFactory.get_psycopg_client()``, and MySQL and
  MariaDB, with ``ClientFactory.get_pymysql_client()``.
* Transactions: ``begin()``, ``commit()``, ``rollback()`` and the
  ``transaction()`` context manager of the clients. See
  :doc:`/guide/transactions`.
* ``close()`` on the clients, which can also be used in a ``with`` statement.
* Joins, aggregates with ``group_by``, and ``offset`` in select queries. See
  :doc:`/guide/queries`.
* Columns for booleans, dates, decimal numbers and binary data, foreign keys
  and indexes. See :doc:`/guide/structures`.
* ``reflect()`` on the clients, which reads the columns of an existing table
  from the database.
* Exceptions of the package, in ``pysqlx.exceptions``. They derive from
  ``RuntimeError``, which was raised before. See :doc:`/guide/errors`.
* Type hints throughout, with a ``py.typed`` marker. ``execute()`` declares
  what each query returns.
* A docstring for every public class, method and function, and this
  documentation.
* The arguments of ``get_sqlite3_client()`` are optional: without them, the
  database is kept in memory.
* ``connection_options`` and the ODBC driver 18 for the SQL Server client.
* ``Pyodbc`` and ``SqliteThree`` can be imported from ``pysqlx.clients``,
  ``IDialect`` from ``pysqlx.dialects``, ``Structure`` from
  ``pysqlx.structures`` and every clause from
  ``pysqlx.structures.columntypes.logicalclause``.

Changed
~~~~~~~

* Python 3.12 or newer is required. Version 1.0.2 was declared for Python
  3.7 to 3.10.
* ``pyodbc`` is no longer installed with the package. Install it with
  ``pip install "pysqlx[odbc]"`` to use SQL Server. The package can be
  imported, and used with SQLite, without ``pyodbc`` and unixODBC.
* Every module is named in lower case after its class, for example
  ``pysqlx.clients.client_factory`` instead of
  ``pysqlx.clients.ClientFactory``. Import the classes from their package,
  which did not change: ``from pysqlx.clients import ClientFactory``.
* All names are quoted in the SQL, so they may be reserved words or contain
  spaces. The SQL of ``get_query_string()`` changed accordingly, for example
  ``FROM [orders]`` instead of ``FROM orders`` with SQLite.
* Columns are checked by identity, which makes the checks of the queries
  effective: a query now rejects a column of another table with
  ``InvalidArgumentError``.
* A select query can be sorted by a column which it does not read. A union
  is sorted by columns of its first table.
* ``top=0`` reads no rows with SQLite, as with SQL Server. It used to read
  all rows.
* A default value of ``0`` or of an empty string is written into the table
  definition. It used to be ignored.
* Column arguments of a wrong type raise ``InvalidArgumentError`` instead of
  ``AssertionError``.
* The SQLite client enforces foreign keys, and converts dates itself instead
  of relying on the converters of ``sqlite3`` which Python deprecated.
* ``IDialect`` and ``IClient`` implement what the databases have in common,
  so a new dialect or client only defines its differences. Dialects and
  clients written for version 1.0.2 need to be adapted.
* ``pysqlx.__version__`` is read from the installed package, and
  ``pysqlx.version_info`` was removed.

Removed
~~~~~~~

* ``pysqlx.queries.GetTableObject``, which no client could execute. Use
  ``reflect()`` instead.

Fixed
~~~~~

* ``ascend_by`` and ``descend_by`` can be used together.
* ``Column.get_index()`` returns the position of the column. It used to
  return 0 for every column.
* Reading a null value from a date and time column of SQLite no longer
  fails.
* A table with a primary key of several columns can be created in SQLite.
* A client whose creation fails no longer reports an ignored
  ``AttributeError`` when it is deleted.

1.0.2 (2022-05-03)
------------------

* Packaging fixes.

1.0.1 (2022-05-03)
------------------

* First release.
