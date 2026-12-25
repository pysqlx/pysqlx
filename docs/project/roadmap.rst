Road Map
========

What is open: work which is planned, defects which are known, and questions
which wait for an answer. An item leaves this page when it is done, and is
then described in the :doc:`changelog`. The reasons behind what was decided
are in :doc:`decisions`.

This page is the only list of open work. Do not keep such a list anywhere
else.

To check
--------

* **Setup of SQL Server on macOS.** Homebrew has no built packages for Intel
  Macs any more, so the job compiled Go, Docker, Lima and OpenSSL 4, and took
  20 to 45 minutes instead of 9. The scripts now download published binaries,
  which could only be tried in CI. Check that the first run of the workflow
  passes, and that the two setup steps are back to about 8 minutes. Remaining
  time is the start of the virtual machine and the download of the image.
* **End of the Intel runners of macOS.** Homebrew warns in the logs that GitHub
  drops them in 2027. The SQL Server job on macOS needs one, so decide by then
  whether to remove it.
* **Runners of macOS which are never assigned.** The daily runs of 2026-12-17
  and of 2026-12-21 to 2026-12-24 failed only because a unit test job got no
  Arm runner within 15 minutes. That is not fixable here; see "The tests on
  macOS are optional" in :doc:`decisions`.
* **Settings of the repository.** These were disabled on 2026-12-25 and are
  for the maintainer to enable: private vulnerability reporting, which
  ``SECURITY.md`` sends reporters to, secret scanning with push protection,
  and the security updates of Dependabot.

To decide
---------

* **Names which were not changed in version 3.** They were noticed in the
  audit of the names, and need a new major version: ``ascend_by`` and
  ``descend_by``, ``val_list``, ``clause0`` and ``clause1``, ``value0`` and
  ``value1``, ``col_obj``, ``append_char_string_column()``, and the capital
  letters in the methods of the dialects, such as
  ``get_Select_table_string()``.
* **Default values.** The ``default_value`` of a column is written into the
  SQL as it is. Accepting a Python value, written as an escaped literal,
  would be safer, but changes what a string means.
* **Decimal numbers on SQLite.** A column declared as ``decimal`` has the
  numeric affinity of SQLite, which turns the text sent by the client into an
  integer or a floating point number. Numbers with more than 15 significant
  digits are rounded when they are stored, so a collation or a function
  cannot bring the digits back. The guide describes the limit. The options:

  * Keep it as it is.
  * Raise an error for a value which would be rounded. No digit is lost
    silently, and files do not change, but code which works today can fail.
  * Declare new columns with a type of text affinity, with a collation and
    aggregates registered by the client. This is exact, but other programs
    cannot sort, compare or index such a column without the collation, and
    existing tables stay as they are or must be converted.
  * Store new columns as integers scaled by ``scale``. This is exact up to 18
    digits and sorts everywhere, but other programs see ``1050`` for
    ``10.50``, and the client must tell the columns of old files apart.

Known defects
-------------

* **Tables in a schema on SQL Server.** ``exists()`` looks a table up by
  its name alone, in every schema.
* **Foreign keys with the same name on PostgreSQL.** ``reflect()`` can mix
  up two foreign keys of different tables which have the same name.

Features
--------

* Read the indexes of a table with ``reflect()``.
* Keep the Unicode flag of character columns in ``reflect()`` on PostgreSQL
  and MySQL.
* Columns for more types, such as times, JSON and UUID. ``reflect()`` raises
  ``UnsupportedOperationError`` for a column of an unknown type.

Project
-------

* Tests of the PostgreSQL and MySQL clients on Windows and macOS, if their
  libraries ever behave differently there.
