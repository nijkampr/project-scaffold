"""Changes to the books' store, applied once each."""
import logging

from ledger_service import outbox, periods

log = logging.getLogger("migrate")

#+ 2025-06-20 migrations: steps are applied once and in order
def apply(conn, steps):
    conn.execute("CREATE TABLE IF NOT EXISTS migrations (name TEXT PRIMARY KEY)")
    done = {row[0] for row in conn.execute("SELECT name FROM migrations")}
    applied = []
    for name, script in steps:
        if name not in done:
            conn.executescript(script)
            conn.execute("INSERT INTO migrations VALUES (?)", (name,))
            log.info("migration applied name=%s", name)
            applied.append(name)
    return applied
#-

#+ 2025-09-22 migrations: closed periods and the outbox
STEPS = (("0001_periods", periods.SCHEMA), ("0002_outbox", outbox.SCHEMA))
#-
