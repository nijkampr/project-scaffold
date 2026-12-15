# Design

The catalog is one table, `books`, in a SQLite file. The path comes from `SHELF_DB_PATH`.

Every module that needs the database calls `db.connect()`. Nothing else opens a connection.

Lists are paged. The page size comes from `SHELF_PAGE_SIZE` and may not pass the limit in `validate.py`.
