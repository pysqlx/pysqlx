-- create_table
CREATE TABLE [shop].[sales].[customers] (
[id] bigint NOT NULL IDENTITY(1, 1),
[full name] nvarchar(50) NOT NULL,
[code] char(3),
[notes] nvarchar(max),
[is_active] bit DEFAULT 1,
[joined] date,
[created] datetime2,
[balance] decimal(10, 2),
[photo] varbinary(max),
[score] float(24),
[level] tinyint DEFAULT 0,
PRIMARY KEY ([id])
)
-- create_table_keys
CREATE TABLE [orders] (
[id] int NOT NULL,
[line] int NOT NULL,
[customer_id] bigint,
[total] float(53),
PRIMARY KEY ([id], [line]),
FOREIGN KEY ([customer_id]) REFERENCES [shop].[sales].[customers] ([id])
)
-- create_table_types
CREATE TABLE [events] (
[starts] time DEFAULT '08:30:00',
[key] uniqueidentifier NOT NULL,
[data] nvarchar(max) COLLATE Latin1_General_BIN2 NOT NULL
)
-- create_database
CREATE DATABASE [shop]
-- create_schema
CREATE SCHEMA [sales] AUTHORIZATION [me]
-- create_index
CREATE UNIQUE INDEX [by name] ON [shop].[sales].[customers] ([full name], [code])
-- drop_table
DROP TABLE [shop].[sales].[customers]
-- drop_database
DROP DATABASE [shop]
-- drop_schema
DROP SCHEMA [sales]
-- drop_index
DROP INDEX [by name] ON [shop].[sales].[customers]
-- exists_table
if exists (
    SELECT 1 FROM [shop].INFORMATION_SCHEMA.TABLES
    WHERE TABLE_TYPE='BASE TABLE'
    AND TABLE_NAME='customers'
    AND TABLE_SCHEMA='sales')
    SELECT 1 AS result;
else
    SELECT 0 AS result;
-- exists_plain_table
if exists (
    SELECT 1 FROM INFORMATION_SCHEMA.TABLES
    WHERE TABLE_TYPE='BASE TABLE'
    AND TABLE_NAME='orders'
    AND TABLE_SCHEMA=SCHEMA_NAME())
    SELECT 1 AS result;
else
    SELECT 0 AS result;
-- exists_database
if exists (
    SELECT name FROM master.sys.databases
    WHERE name='shop')
    SELECT 1 AS result;
else
    SELECT 0 AS result;
-- exists_schema
if exists (
    SELECT SCHEMA_NAME FROM INFORMATION_SCHEMA.SCHEMATA
    WHERE SCHEMA_NAME='sales')
    SELECT 1 AS result;
else
    SELECT 0 AS result;
-- exists_index
if exists (
    SELECT 1 FROM [shop].sys.indexes
    WHERE name='by name'
    AND object_id=OBJECT_ID('[shop].[sales].[customers]'))
    SELECT 1 AS result;
else
    SELECT 0 AS result;
-- empty
SELECT COUNT(*) FROM [orders]
-- length
SELECT COUNT(*) FROM [orders]
-- truncate
TRUNCATE TABLE [orders]
-- insert
INSERT INTO [orders] ([id],
[line],
[customer_id],
[total]) VALUES (?, ?, ?, ?)
-- insert_columns
INSERT INTO [shop].[sales].[customers] ([full name],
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
DELETE FROM [shop].[sales].[customers] WHERE (([full name] = 'O''Brien') AND ([created] > '2024-01-02T03:04:05.000')) OR (([code] NOT IN ( 'a', 'b' )) AND ([id] NOT BETWEEN 1 AND 9))
-- delete ["O'Brien", datetime.datetime(2024, 1, 2, 3, 4, 5), 'a', 'b', 1, 9]
DELETE FROM [shop].[sales].[customers] WHERE (([full name] = ?) AND ([created] > ?)) OR (([code] NOT IN ( ?, ? )) AND ([id] NOT BETWEEN ? AND ?))
-- select
SELECT [id],
[line],
[customer_id],
[total] FROM [orders]
-- select_condition
SELECT [id],
[full name] FROM [shop].[sales].[customers] WHERE (([full name] = 'O''Brien') AND ([created] > '2024-01-02T03:04:05.000')) OR (([code] NOT IN ( 'a', 'b' )) AND ([id] NOT BETWEEN 1 AND 9))
-- select_condition ["O'Brien", datetime.datetime(2024, 1, 2, 3, 4, 5), 'a', 'b', 1, 9]
SELECT [id],
[full name] FROM [shop].[sales].[customers] WHERE (([full name] = ?) AND ([created] > ?)) OR (([code] NOT IN ( ?, ? )) AND ([id] NOT BETWEEN ? AND ?))
-- select_values
SELECT [id] FROM [shop].[sales].[customers] WHERE ((((((([full name] LIKE 'a%') AND ([code] IS NULL)) AND ([created] != '2024-01-02')) AND ([code] <= [full name])) AND ([id] >= 1.5)) AND ([full name] < 1)) AND ([code] = 0x01ff)) AND ([full name] IS NULL)
-- select_values ['a%', datetime.date(2024, 1, 2), 1.5, True, b'\x01\xff']
SELECT [id] FROM [shop].[sales].[customers] WHERE ((((((([full name] LIKE ?) AND ([code] IS NULL)) AND ([created] != ?)) AND ([code] <= [full name])) AND ([id] >= ?)) AND ([full name] < ?)) AND ([code] = ?)) AND ([full name] IS NULL)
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
SELECT TOP (5) [total] FROM [orders]
-- select_sorted
SELECT [total] FROM [orders] ORDER BY [id] ASC,
[line] DESC,
[total] DESC
-- select_offset
SELECT [total] FROM [orders] ORDER BY [id] ASC OFFSET 10 ROWS FETCH NEXT 5 ROWS ONLY
-- select_offset_only
SELECT [total] FROM [orders] ORDER BY [id] DESC OFFSET 10 ROWS
-- select_offset_unsorted
InvalidArgumentError: SQL Server needs ascend_by or descend_by to use offset
-- select_aggregates
SELECT [customer_id],
COUNT(*),
COUNT([total]),
SUM([total]),
AVG([total]),
MIN([total]),
MAX([total]) FROM [orders] GROUP BY [customer_id] ORDER BY [customer_id] ASC
-- select_join
SELECT TOP (3) [shop].[sales].[customers].[full name],
SUM([orders].[total]) FROM [orders] LEFT JOIN [shop].[sales].[customers] ON [orders].[customer_id] = [shop].[sales].[customers].[id] WHERE [orders].[total] > 10 GROUP BY [shop].[sales].[customers].[full name] ORDER BY [shop].[sales].[customers].[full name] DESC
-- select_join [10]
SELECT TOP (3) [shop].[sales].[customers].[full name],
SUM([orders].[total]) FROM [orders] LEFT JOIN [shop].[sales].[customers] ON [orders].[customer_id] = [shop].[sales].[customers].[id] WHERE [orders].[total] > ? GROUP BY [shop].[sales].[customers].[full name] ORDER BY [shop].[sales].[customers].[full name] DESC
-- select_having
SELECT [customer_id],
SUM([total]) FROM [orders] WHERE [total] > 1 GROUP BY [customer_id] HAVING ((SUM([total]) >= 10) AND (COUNT(*) != 2)) AND (AVG([total]) BETWEEN 1 AND 5) ORDER BY [customer_id] ASC
-- select_having [1, 10, 2, 1, 5]
SELECT [customer_id],
SUM([total]) FROM [orders] WHERE [total] > ? GROUP BY [customer_id] HAVING ((SUM([total]) >= ?) AND (COUNT(*) != ?)) AND (AVG([total]) BETWEEN ? AND ?) ORDER BY [customer_id] ASC
-- select_sorted_by_aggregate
SELECT [customer_id] FROM [orders] GROUP BY [customer_id] ORDER BY COUNT(*) ASC,
[customer_id] ASC,
SUM([total]) DESC OFFSET 10 ROWS FETCH NEXT 5 ROWS ONLY
-- select_join_sorted_by_aggregate
SELECT TOP (3) [shop].[sales].[customers].[full name],
MAX([o 2].[total]) FROM [orders] INNER JOIN [shop].[sales].[customers] ON [orders].[customer_id] = [shop].[sales].[customers].[id] INNER JOIN [orders] [o 2] ON [orders].[customer_id] = [o 2].[customer_id] GROUP BY [shop].[sales].[customers].[full name] ORDER BY MAX([o 2].[total]) DESC,
[shop].[sales].[customers].[full name] DESC
-- select_alias
SELECT [orders].[id],
[o 2].[id] FROM [orders] INNER JOIN [orders] [o 2] ON ([orders].[customer_id] = [o 2].[customer_id]) AND ([orders].[total] < [o 2].[total])
-- select_only_alias
SELECT TOP (1) [id] FROM [orders] [o 2]
-- reflect
SELECT c.COLUMN_NAME, c.DATA_TYPE, c.CHARACTER_MAXIMUM_LENGTH,
c.NUMERIC_PRECISION, c.NUMERIC_SCALE, c.IS_NULLABLE, c.COLUMN_DEFAULT,
(SELECT COUNT(*) FROM [shop].INFORMATION_SCHEMA.TABLE_CONSTRAINTS tc
JOIN [shop].INFORMATION_SCHEMA.KEY_COLUMN_USAGE k ON k.CONSTRAINT_NAME = tc.CONSTRAINT_NAME
AND k.TABLE_SCHEMA = tc.TABLE_SCHEMA AND k.TABLE_NAME = tc.TABLE_NAME
WHERE tc.CONSTRAINT_TYPE = 'PRIMARY KEY' AND k.TABLE_SCHEMA = c.TABLE_SCHEMA
AND k.TABLE_NAME = c.TABLE_NAME AND k.COLUMN_NAME = c.COLUMN_NAME),
(SELECT COUNT(*) FROM [shop].sys.identity_columns i WHERE i.object_id = OBJECT_ID('[shop].[sales].[customers]') AND i.name = c.COLUMN_NAME), NULL, NULL
FROM [shop].INFORMATION_SCHEMA.COLUMNS c
WHERE c.TABLE_NAME = 'customers'
AND c.TABLE_SCHEMA = 'sales'
ORDER BY c.ORDINAL_POSITION
-- reflect_plain
SELECT c.COLUMN_NAME, c.DATA_TYPE, c.CHARACTER_MAXIMUM_LENGTH,
c.NUMERIC_PRECISION, c.NUMERIC_SCALE, c.IS_NULLABLE, c.COLUMN_DEFAULT,
(SELECT COUNT(*) FROM INFORMATION_SCHEMA.TABLE_CONSTRAINTS tc
JOIN INFORMATION_SCHEMA.KEY_COLUMN_USAGE k ON k.CONSTRAINT_NAME = tc.CONSTRAINT_NAME
AND k.TABLE_SCHEMA = tc.TABLE_SCHEMA AND k.TABLE_NAME = tc.TABLE_NAME
WHERE tc.CONSTRAINT_TYPE = 'PRIMARY KEY' AND k.TABLE_SCHEMA = c.TABLE_SCHEMA
AND k.TABLE_NAME = c.TABLE_NAME AND k.COLUMN_NAME = c.COLUMN_NAME),
(SELECT COUNT(*) FROM sys.identity_columns i WHERE i.object_id = OBJECT_ID('[orders]') AND i.name = c.COLUMN_NAME), NULL, NULL
FROM INFORMATION_SCHEMA.COLUMNS c
WHERE c.TABLE_NAME = 'orders'
AND c.TABLE_SCHEMA = SCHEMA_NAME()
ORDER BY c.ORDINAL_POSITION
-- select_distinct
SELECT DISTINCT [full name], [code] FROM [shop].[sales].[customers] WHERE [code] != 'x' ORDER BY [full name] ASC, [code] DESC
-- select_distinct ['x']
SELECT DISTINCT [full name], [code] FROM [shop].[sales].[customers] WHERE [code] != ? ORDER BY [full name] ASC, [code] DESC
-- union
SELECT [id] FROM (
SELECT [id] FROM [shop].[sales].[customers] WHERE [full name] = 'a'
) [customers]
UNION ALL
SELECT [customer_id] FROM (
SELECT [customer_id] FROM [orders] WHERE [total] > 1
) [orders]
ORDER BY
[id] DESC
-- union ['a', 1]
SELECT [id] FROM (
SELECT [id] FROM [shop].[sales].[customers] WHERE [full name] = ?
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
[code] FROM [shop].[sales].[customers] WHERE [full name] = 'a'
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
[code] FROM [shop].[sales].[customers] WHERE [full name] = ?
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
SELECT fk.name, pc.name,
CASE WHEN rt.schema_id = pt.schema_id THEN NULL ELSE rs.name END,
rt.name, rc.name
FROM sys.foreign_keys fk
JOIN sys.foreign_key_columns fkc ON fkc.constraint_object_id = fk.object_id
JOIN sys.tables pt ON pt.object_id = fk.parent_object_id
JOIN sys.columns pc ON pc.object_id = fkc.parent_object_id
AND pc.column_id = fkc.parent_column_id
JOIN sys.tables rt ON rt.object_id = fkc.referenced_object_id
JOIN sys.columns rc ON rc.object_id = fkc.referenced_object_id
AND rc.column_id = fkc.referenced_column_id
JOIN sys.schemas rs ON rs.schema_id = rt.schema_id
WHERE fk.parent_object_id = OBJECT_ID('[orders]')
ORDER BY fk.name, fkc.constraint_column_id
-- indexes of orders
SELECT i.name, c.name, i.is_unique
FROM sys.indexes i
JOIN sys.index_columns ic ON ic.object_id = i.object_id AND ic.index_id = i.index_id
JOIN sys.columns c ON c.object_id = ic.object_id AND c.column_id = ic.column_id
WHERE i.object_id = OBJECT_ID('[orders]') AND i.type IN (1, 2)
AND i.is_primary_key = 0 AND i.has_filter = 0
AND i.is_disabled = 0 AND i.is_hypothetical = 0 AND ic.key_ordinal > 0
ORDER BY i.name, ic.key_ordinal
-- foreign keys of customers
SELECT fk.name, pc.name,
CASE WHEN rt.schema_id = pt.schema_id THEN NULL ELSE rs.name END,
rt.name, rc.name
FROM [shop].sys.foreign_keys fk
JOIN [shop].sys.foreign_key_columns fkc ON fkc.constraint_object_id = fk.object_id
JOIN [shop].sys.tables pt ON pt.object_id = fk.parent_object_id
JOIN [shop].sys.columns pc ON pc.object_id = fkc.parent_object_id
AND pc.column_id = fkc.parent_column_id
JOIN [shop].sys.tables rt ON rt.object_id = fkc.referenced_object_id
JOIN [shop].sys.columns rc ON rc.object_id = fkc.referenced_object_id
AND rc.column_id = fkc.referenced_column_id
JOIN [shop].sys.schemas rs ON rs.schema_id = rt.schema_id
WHERE fk.parent_object_id = OBJECT_ID('[shop].[sales].[customers]')
ORDER BY fk.name, fkc.constraint_column_id
-- indexes of customers
SELECT i.name, c.name, i.is_unique
FROM [shop].sys.indexes i
JOIN [shop].sys.index_columns ic ON ic.object_id = i.object_id AND ic.index_id = i.index_id
JOIN [shop].sys.columns c ON c.object_id = ic.object_id AND c.column_id = ic.column_id
WHERE i.object_id = OBJECT_ID('[shop].[sales].[customers]') AND i.type IN (1, 2)
AND i.is_primary_key = 0 AND i.has_filter = 0
AND i.is_disabled = 0 AND i.is_hypothetical = 0 AND ic.key_ordinal > 0
ORDER BY i.name, ic.key_ordinal
