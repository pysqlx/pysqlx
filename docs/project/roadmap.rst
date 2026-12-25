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
* **Fixes for SQL Server of 2026-12-25.** They were written without a server:
  CI is their first run. The changes are ``datetime2``, ``varchar(max)``, the
  catalogs of another database, the identity columns and ``TOP (0)``.
* **Default values read from MariaDB.** It describes them in another way than
  MySQL. ``reflect()`` allows for that, but no test runs against MariaDB.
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
* **Sorting in both directions.** All columns of ``ascend_by`` come before
  those of ``descend_by``, so ``ORDER BY a DESC, b ASC`` cannot be written.
  This belongs to the renaming of the two arguments.
* **The tables of a union.** ``table_list`` repeats what the select queries
  know. It can go with the next major version.
* **Default values.** The ``default_value`` of a column is written into the
  SQL as it is. Accepting a Python value, written as an escaped literal,
  would be safer, but changes what a string means.

Known defects
-------------

* **A trusted connection to SQL Server** still needs a user name and a
  password, which are not used.

Features
--------

None is planned.

Project
-------

* Tests of the PostgreSQL and MySQL clients on Windows and macOS, if their
  libraries ever behave differently there.
