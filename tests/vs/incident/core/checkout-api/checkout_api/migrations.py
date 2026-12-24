"""Changes to the order store, applied once each, in order."""
import logging

from checkout_api import coupons, idempotency, outbox

log = logging.getLogger("migrate")

#+ 2025-06-12 migrations: apply each step once
def apply(conn, steps):
    conn.execute("CREATE TABLE IF NOT EXISTS migrations (name TEXT PRIMARY KEY)")
    done = {row[0] for row in conn.execute("SELECT name FROM migrations")}
    applied = []
    for name, script in steps:
        if name in done:
            continue
        conn.executescript(script)
        conn.execute("INSERT INTO migrations VALUES (?)", (name,))
        log.info("migration applied name=%s", name)
        applied.append(name)
    return applied
#-

#+ 2025-07-30 migrations: coupons, request keys and the outbox
STEPS = (("0001_coupons", coupons.SCHEMA), ("0002_request_keys", idempotency.SCHEMA), ("0003_outbox", outbox.SCHEMA))
#-
