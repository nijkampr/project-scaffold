# Database

One SQLite file. The schema is in `src/toolhire/schema/`.

- `001_tables.sql` holds every table. It runs on each start and only makes what is missing, so a new table goes in there.
- A new column goes into the CREATE TABLE of its table in that file, and into `LATER_COLUMNS` in `store/db.py` so that an older database
  gets it.
- Files with a higher number run once each, in order, and `schema_files` records which ran. `002_indexes.sql` holds the indexes.

`store/exchange.py` lists the tables of the JSON and CSV exports, in the order an import needs them.
