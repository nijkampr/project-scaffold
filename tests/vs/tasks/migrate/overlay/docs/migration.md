# Migrating version 1 files to version 2

Status: not built yet. Version 1 files have `user_version` 1 and a nullable REAL column `price` (euros) instead of `price_cents`:

```sql
CREATE TABLE orders (
  id INTEGER PRIMARY KEY,
  created TEXT NOT NULL,
  weight_g INTEGER NOT NULL,
  zone INTEGER NOT NULL,
  price REAL
)
```

Write `parcel.migrate.migrate(path)`. It upgrades one database file in place to version 2 (`ops.md`). It raises `parcel.migrate.MigrationError`, a `ValueError`, when it refuses or fails.

1. Before it changes anything it copies the database file to `<path>.v1.bak`. If that file already exists it raises `MigrationError` and changes nothing: an old backup is never overwritten.
2. Every price becomes whole cents, rounded half up, worked out from the decimal text of the price. 12.34 is 1234 cents, 0.125 is 13 and 2.675 is 268 (a float multiplication gives 267).
3. A price that is NULL, not a number, negative or not finite is an error. The message of `MigrationError` names the id of the lowest bad order.
4. All or nothing. When anything fails, the file keeps its version 1 schema, every row and `user_version` 1, with no leftover table or column. A backup that was made stays.
5. `user_version` becomes 2 together with the rest of the change, never earlier.
6. On a version 2 file it does nothing (no backup either) and returns False. After a migration it returns True. For any other version, or a file without an `orders` table, it raises `MigrationError` and changes nothing.
7. After the migration `orders` has the version 2 columns of `ops.md` and no `price` column. Ids and all other values are untouched.
