-- create_table
CREATE TABLE [customers] (
[id] integer NOT NULL PRIMARY KEY AUTOINCREMENT,
[full name] nvarchar(50) NOT NULL,
[code] char(3),
[notes] text,
[is_active] boolean DEFAULT 1,
[joined] date,
[created] datetime,
[balance] decimal(10, 2),
[photo] blob,
[score] real,
[level] integer DEFAULT 0
)
-- create_table_keys
CREATE TABLE [orders] (
[id] integer NOT NULL,
[line] integer NOT NULL,
[customer_id] integer,
[total] real,
PRIMARY KEY ([id], [line]),
FOREIGN KEY ([customer_id]) REFERENCES [customers] ([id])
)
-- create_table_types
CREATE TABLE [events] (
[starts] time DEFAULT '08:30:00',
[key] uuid NOT NULL,
[data] json text NOT NULL
)
-- create_database
UnsupportedOperationError: database creation is not supported in SQLite
-- create_schema
UnsupportedOperationError: schema creation is not supported in SQLite
-- create_index
CREATE UNIQUE INDEX [by name] ON [customers] ([full name], [code])
-- drop_table
DROP TABLE [customers]
-- drop_database
UnsupportedOperationError: database dropping is not supported in SQLite
-- drop_schema
UnsupportedOperationError: schema dropping is not supported in SQLite
-- drop_index
DROP INDEX [by name]
-- exists_table
SELECT COUNT(*) FROM sqlite_master WHERE type='table' AND name='customers'
-- exists_plain_table
SELECT COUNT(*) FROM sqlite_master WHERE type='table' AND name='orders'
-- exists_database
UnsupportedOperationError: database checks are not supported in SQLite
-- exists_schema
UnsupportedOperationError: schema checks are not supported in SQLite
-- exists_index
SELECT COUNT(*) FROM sqlite_master WHERE type='index' AND name='by name'
-- empty
SELECT COUNT(*) FROM [orders]
-- length
SELECT COUNT(*) FROM [orders]
-- truncate
DELETE FROM [orders]
-- insert
INSERT INTO [orders] ([id],
[line],
[customer_id],
[total]) VALUES (?, ?, ?, ?)
-- insert_columns
INSERT INTO [customers] ([full name],
[code]) VALUES (?, ?)
-- update
UPDATE [orders]
SET [total]=?
WHERE [id] = 3
-- update [3]
UPDATE [orders]
SET [total]=?
WHERE [id] = ?
-- delete
DELETE FROM [customers] WHERE (([full name] = 'O''Brien') AND ([created] > '2024-01-02 03:04:05')) OR (([code] NOT IN ( 'a', 'b' )) AND ([id] NOT BETWEEN 1 AND 9))
-- delete ["O'Brien", datetime.datetime(2024, 1, 2, 3, 4, 5), 'a', 'b', 1, 9]
DELETE FROM [customers] WHERE (([full name] = ?) AND ([created] > ?)) OR (([code] NOT IN ( ?, ? )) AND ([id] NOT BETWEEN ? AND ?))
-- select
SELECT [id],
[line],
[customer_id],
[total] FROM [orders]
-- select_condition
SELECT [id],
[full name] FROM [customers] WHERE (([full name] = 'O''Brien') AND ([created] > '2024-01-02 03:04:05')) OR (([code] NOT IN ( 'a', 'b' )) AND ([id] NOT BETWEEN 1 AND 9))
-- select_condition ["O'Brien", datetime.datetime(2024, 1, 2, 3, 4, 5), 'a', 'b', 1, 9]
SELECT [id],
[full name] FROM [customers] WHERE (([full name] = ?) AND ([created] > ?)) OR (([code] NOT IN ( ?, ? )) AND ([id] NOT BETWEEN ? AND ?))
-- select_values
SELECT [id] FROM [customers] WHERE ((((((([full name] LIKE 'a%') AND ([code] IS NULL)) AND ([created] != '2024-01-02')) AND ([code] <= [full name])) AND ([id] >= 1.5)) AND ([full name] < 1)) AND ([code] = X'01ff')) AND ([full name] = NULL)
-- select_values ['a%', datetime.date(2024, 1, 2), 1.5, True, b'\x01\xff', None]
SELECT [id] FROM [customers] WHERE ((((((([full name] LIKE ?) AND ([code] IS NULL)) AND ([created] != ?)) AND ([code] <= [full name])) AND ([id] >= ?)) AND ([full name] < ?)) AND ([code] = ?)) AND ([full name] = ?)
-- select_empty_lists
SELECT [total] FROM [orders] WHERE (1 = 0) OR ((1 = 1) AND ([total] > 1))
-- select_empty_lists [1]
SELECT [total] FROM [orders] WHERE (1 = 0) OR ((1 = 1) AND ([total] > ?))
-- select_time
SELECT [starts] FROM [events] WHERE [starts] BETWEEN '08:30:00' AND '17:00:00.250000'
-- select_time [datetime.time(8, 30), datetime.time(17, 0, 0, 250000)]
SELECT [starts] FROM [events] WHERE [starts] BETWEEN ? AND ?
-- select_uuid
SELECT [key] FROM [events] WHERE [key] = '12345678-1234-5678-1234-567812345678'
-- select_uuid [UUID('12345678-1234-5678-1234-567812345678')]
SELECT [key] FROM [events] WHERE [key] = ?
-- select_json
SELECT [data] FROM [events] WHERE ([data] = '{"a":[1,null],"b":"it''s"}') OR ([data] IN ( '"x"', '5' ))
-- select_json ['{"a":[1,null],"b":"it\'s"}', '"x"', '5']
SELECT [data] FROM [events] WHERE ([data] = ?) OR ([data] IN ( ?, ? ))
-- select_top
SELECT [total] FROM [orders] LIMIT 5
-- select_sorted
SELECT [total] FROM [orders] ORDER BY [id] ASC,
[line] DESC,
[total] DESC
-- select_offset
SELECT [total] FROM [orders] ORDER BY [id] ASC LIMIT 5 OFFSET 10
-- select_offset_only
SELECT [total] FROM [orders] ORDER BY [id] DESC LIMIT -1 OFFSET 10
-- select_offset_unsorted
SELECT [total] FROM [orders] LIMIT -1 OFFSET 10
-- select_aggregates
SELECT [customer_id],
COUNT(*),
COUNT([total]),
SUM([total]),
AVG([total]),
MIN([total]),
MAX([total]) FROM [orders] GROUP BY [customer_id] ORDER BY [customer_id] ASC
-- select_join
SELECT [customers].[full name],
SUM([orders].[total]) FROM [orders] LEFT JOIN [customers] ON [orders].[customer_id] = [customers].[id] WHERE [orders].[total] > 10 GROUP BY [customers].[full name] ORDER BY [customers].[full name] DESC LIMIT 3
-- select_join [10]
SELECT [customers].[full name],
SUM([orders].[total]) FROM [orders] LEFT JOIN [customers] ON [orders].[customer_id] = [customers].[id] WHERE [orders].[total] > ? GROUP BY [customers].[full name] ORDER BY [customers].[full name] DESC LIMIT 3
-- select_having
SELECT [customer_id],
SUM([total]) FROM [orders] WHERE [total] > 1 GROUP BY [customer_id] HAVING ((SUM([total]) >= 10) AND (COUNT(*) != 2)) AND (AVG([total]) BETWEEN 1 AND 5) ORDER BY [customer_id] ASC
-- select_having [1, 10, 2, 1, 5]
SELECT [customer_id],
SUM([total]) FROM [orders] WHERE [total] > ? GROUP BY [customer_id] HAVING ((SUM([total]) >= ?) AND (COUNT(*) != ?)) AND (AVG([total]) BETWEEN ? AND ?) ORDER BY [customer_id] ASC
-- select_sorted_by_aggregate
SELECT [customer_id] FROM [orders] GROUP BY [customer_id] ORDER BY COUNT(*) ASC,
[customer_id] ASC,
SUM([total]) DESC LIMIT 5 OFFSET 10
-- select_join_sorted_by_aggregate
SELECT [customers].[full name],
MAX([o 2].[total]) FROM [orders] INNER JOIN [customers] ON [orders].[customer_id] = [customers].[id] INNER JOIN [orders] [o 2] ON [orders].[customer_id] = [o 2].[customer_id] GROUP BY [customers].[full name] ORDER BY MAX([o 2].[total]) DESC,
[customers].[full name] DESC LIMIT 3
-- select_alias
SELECT [orders].[id],
[o 2].[id] FROM [orders] INNER JOIN [orders] [o 2] ON ([orders].[customer_id] = [o 2].[customer_id]) AND ([orders].[total] < [o 2].[total])
-- select_only_alias
SELECT [id] FROM [orders] [o 2] LIMIT 1
-- reflect
SELECT p.name, p.type, p."notnull", p.dflt_value, p.pk,
(SELECT sql FROM sqlite_master WHERE type='table' AND name='customers')
FROM pragma_table_info('customers') p ORDER BY p.cid
-- reflect_plain
SELECT p.name, p.type, p."notnull", p.dflt_value, p.pk,
(SELECT sql FROM sqlite_master WHERE type='table' AND name='orders')
FROM pragma_table_info('orders') p ORDER BY p.cid
-- select_distinct
SELECT DISTINCT [full name], [code] FROM [customers] WHERE [code] != 'x' ORDER BY [full name] ASC, [code] DESC
-- select_distinct ['x']
SELECT DISTINCT [full name], [code] FROM [customers] WHERE [code] != ? ORDER BY [full name] ASC, [code] DESC
-- union
SELECT [id] FROM (
SELECT [id] FROM [customers] WHERE [full name] = 'a'
) [customers]
UNION ALL
SELECT [customer_id] FROM (
SELECT [customer_id] FROM [orders] WHERE [total] > 1
) [orders]
ORDER BY
[id] DESC
-- union ['a', 1]
SELECT [id] FROM (
SELECT [id] FROM [customers] WHERE [full name] = ?
) [customers]
UNION ALL
SELECT [customer_id] FROM (
SELECT [customer_id] FROM [orders] WHERE [total] > ?
) [orders]
ORDER BY
[id] DESC
-- union_condition
SELECT [id],
[code] FROM (
SELECT [id],
[code] FROM [customers] WHERE [full name] = 'a'
) [customers] WHERE ([id] > 2) AND ([code] != 'b')
UNION
SELECT [customer_id],
[line] FROM (
SELECT [customer_id],
[line] FROM [orders] WHERE [total] > 1
) [orders] WHERE ([customer_id] > 2) AND ([line] != 'b')
ORDER BY
[id] ASC
-- union_condition ['a', 2, 'b', 1, 2, 'b']
SELECT [id],
[code] FROM (
SELECT [id],
[code] FROM [customers] WHERE [full name] = ?
) [customers] WHERE ([id] > ?) AND ([code] != ?)
UNION
SELECT [customer_id],
[line] FROM (
SELECT [customer_id],
[line] FROM [orders] WHERE [total] > ?
) [orders] WHERE ([customer_id] > ?) AND ([line] != ?)
ORDER BY
[id] ASC
-- foreign keys of orders
SELECT id, "from", NULL, "table", "to"
FROM pragma_foreign_key_list('orders') ORDER BY id, seq
-- indexes of orders
SELECT i.name, c.name, i."unique"
FROM pragma_index_list('orders') i JOIN pragma_index_info(i.name) c
WHERE i.origin != 'pk' AND i.partial = 0
ORDER BY i.name, c.seqno
-- foreign keys of customers
SELECT id, "from", NULL, "table", "to"
FROM pragma_foreign_key_list('customers') ORDER BY id, seq
-- indexes of customers
SELECT i.name, c.name, i."unique"
FROM pragma_index_list('customers') i JOIN pragma_index_info(i.name) c
WHERE i.origin != 'pk' AND i.partial = 0
ORDER BY i.name, c.seqno
