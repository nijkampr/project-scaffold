# Operations

The orders live in one SQLite file. The schema version is `PRAGMA user_version`; the current version is 2.

```sql
CREATE TABLE orders (
  id INTEGER PRIMARY KEY,
  created TEXT NOT NULL,
  weight_g INTEGER NOT NULL,
  zone INTEGER NOT NULL,
  price_cents INTEGER NOT NULL
)
```

`store.connect` creates this schema in a new file and sets `user_version` to 2.

A table `credits` (id, order_id, parcel, cents, reason) holds credit notes. `store.connect` creates it when it is missing, also in an older version 2 file, and does not change `user_version`.
