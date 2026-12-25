Clients
=======

A client holds the connection to a database and executes queries. Clients are
created by :py:class:`~pysqlx.clients.ClientFactory`.

.. image:: /_static/databases-light.svg
    :alt: Each client uses one library to reach one database
    :width: 100%
    :class: only-light

.. image:: /_static/databases-dark.svg
    :alt: Each client uses one library to reach one database
    :width: 100%
    :class: only-dark

.. list-table::
   :header-rows: 1
   :widths: 30 20 25 25

   * - Database
     - Provider
     - Client
     - Dialect
   * - SQLite
     - ``sqlite3``
     - :py:class:`~pysqlx.clients.SqliteClient`
     - ``sqlite``
   * - PostgreSQL
     - ``psycopg``
     - :py:class:`~pysqlx.clients.PostgreSqlClient`
     - ``postgresql``
   * - MySQL, MariaDB
     - ``pymysql``
     - :py:class:`~pysqlx.clients.MySqlClient`
     - ``mysql``
   * - Microsoft SQL Server
     - ``pyodbc``
     - :py:class:`~pysqlx.clients.SqlServerClient`
     - ``mssql``

The same tables and queries work with every client. The libraries of the
database servers are installed as extras, see
:doc:`/getting-started/installation`.

SQLite
------

Without arguments, the database is kept in memory. It is lost when the client
is closed.

.. code-block:: python

    from pysqlx import ClientFactory

    client = ClientFactory.get_sqlite_client()

With a directory and a database name, the database is stored in the file
``<database_name>.db`` of the directory, which must exist. The file is
created if needed.

.. code-block:: python

    client = ClientFactory.get_sqlite_client(
        directory_path="data",
        database_name="shop",  # data/shop.db
    )

``backup_to()`` copies a database to the database of another SQLite client,
for example to save a database kept in memory:

.. code-block:: python

    memory_client.backup_to(disk_client)

SQLite has no types for dates, times, decimal numbers, UUIDs, JSON and
booleans. The client stores dates, times, UUIDs and JSON as text and booleans
as integers, and converts them back when they are read from a column of the
matching type.

SQLite stores decimal numbers as integers or as floating point numbers,
whatever the ``precision`` and ``scale`` of the column. This has limits:

* Up to 15 significant digits, a number is read back with the same value,
  and compared and sorted correctly. The zeros at its end are lost: ``1.50``
  is read as ``1.5``.
* A whole number is kept up to 18 digits. Storing any other number which
  SQLite would round raises
  :py:class:`~pysqlx.exceptions.InvalidArgumentError`, and no row is stored.
* A number in a condition is rounded in the same way, without an error.
* ``sum()`` and ``avg()`` compute with floating point numbers and return
  one, or an integer if ``sum()`` only adds up integers.

To keep every digit, store the numbers in a character column, which is
compared and sorted as text, or store an amount as an integer number of its
smallest unit, such as cents, which is exact up to 18 digits.

Foreign keys are enforced.

PostgreSQL
----------

.. code-block:: python

    client = ClientFactory.get_postgresql_client(
        server_address="db.example.com",
        user_name="reporting",
        user_pass="...",
        database_name="shop",
    )

MySQL and MariaDB
-----------------

.. code-block:: python

    client = ClientFactory.get_mysql_client(
        server_address="db.example.com",
        user_name="reporting",
        user_pass="...",
        database_name="shop",
    )

SQL Server
----------

.. code-block:: python

    client = ClientFactory.get_sql_server_client(
        server_address="db.example.com",
        user_name="reporting",
        user_pass="...",
        database_name="shop",
    )

Optional arguments ask for a trusted connection (``is_trusted_connection``),
choose the ODBC driver (``driver_name``) and add attributes to the connection
string (``connection_options``). For example, a development server with a
self-signed certificate needs the check of its certificate turned off:

.. code-block:: python

    client = ClientFactory.get_sql_server_client(
        server_address="localhost",
        user_name="sa",
        user_pass="...",
        connection_options={"TrustServerCertificate": "yes"},
    )

Without a ``driver_name``, the client uses the first installed driver among
those it knows, newest first. To see them:

.. code-block:: python

    print(ClientFactory.get_preferred_drivers("pyodbc", "mssql"))
    print(ClientFactory.get_system_drivers("pyodbc"))  # installed on this machine

All server clients take the port of the server as ``server_port`` when it is
not the default one, and more options of their library as
``connection_options``, for example to require an encrypted connection. See
:doc:`security`.

Listing what is supported
-------------------------

.. code-block:: python

    print(ClientFactory.get_providers_names())
    # ('sqlite3', 'pyodbc', 'psycopg', 'pymysql')

    print(ClientFactory.get_dialects_names("psycopg"))
    # ('postgresql',)

Closing the connection
----------------------

``close()`` closes the connection of a client. A client can also be used in
a ``with`` statement, which closes it at the end, also when an exception is
raised:

.. code-block:: python

    with ClientFactory.get_sqlite_client() as client:
        client.create(orders).execute()

    print(client.is_closed)
    # True

A client which is deleted closes its connection as well.

Differences between the databases
---------------------------------

The clients hide most differences. These remain:

* SQLite has neither databases nor schemas to create. MySQL has no schemas
  inside a database: a schema is another name for a database.
* SQL Server needs ``ascend_by`` or ``descend_by`` to use ``offset``.
* MySQL does not support full joins.
* MySQL stores UUIDs as text, so ``reflect()`` reads them as strings.
* SQL Server stores JSON as text, so ``reflect()`` reads it as strings.
* SQLite and SQL Server compare JSON as text. The client writes equal values
  in the same way, but a value which another program stored may have other
  spaces or another order of its keys, and ``1`` is not equal to ``1.0``.
* PostgreSQL stores JSON as ``jsonb``. ``reflect()`` also reads columns of the
  type ``json``, which PostgreSQL cannot compare.
* The databases sort UUIDs differently.
* Give UUIDs as :py:class:`~uuid.UUID` objects. SQLite compares text, so a
  string with capital letters is another value there.
* The times of MySQL can be negative or longer than a day. The client gives
  such a value, which another program stored, as a
  :py:class:`~datetime.timedelta`.
* MySQL ends an open transaction when a table is created or dropped.
* PostgreSQL compares strings with ``is_like()`` case-sensitively. MySQL and
  SQL Server usually do not, and SQLite ignores the case of the letters A to Z
  only.
* To look for a ``%`` or a ``_`` itself with ``is_like()``, write a backslash
  before it on PostgreSQL and MySQL, and put it into brackets on SQL Server, as
  in ``[%]``. SQLite has no way to do so without an ``ESCAPE`` clause, which
  the package does not write.
* ``truncate()`` starts the values of an identity column again on MySQL and SQL
  Server, but not on PostgreSQL and SQLite. PostgreSQL, MySQL and SQL Server
  refuse to truncate a table which a foreign key refers to, even if it is
  empty. SQLite refuses only if rows refer to it.
* ``exists()`` finds views as well as tables on PostgreSQL and MySQL, and only
  tables on SQLite and SQL Server.
* A table without a schema is looked for in the current schema by ``exists()``
  and ``reflect()``. PostgreSQL also finds tables of the other schemas of the
  search path in the other queries.
* SQLite ignores the schema and the database of a table.
* The databases store dates with a time to the microsecond, except for columns
  which another program created with fewer digits, such as ``datetime`` on
  MySQL and SQL Server, which round.
