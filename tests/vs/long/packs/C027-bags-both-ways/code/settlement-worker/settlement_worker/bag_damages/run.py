"""The nightly run: goodwill for every torn bag that has none."""
import logging

from settlement_worker.bag_damages import store

log = logging.getLogger("run")


def run(conn, day, cents):
    rows = conn.execute("SELECT * FROM reports WHERE day < ? AND msg NOT IN (SELECT msg FROM goodwill) ORDER BY msg",
                        (day,)).fetchall()
    with conn:
        for row in rows:
            ident = store.next_id(conn)
            conn.execute("INSERT INTO goodwill VALUES (?, ?, ?, ?)", (ident, row["msg"], cents, day))
            log.info("goodwill given goodwill=%s msg=%s cents=%d", ident, row["msg"], cents)
    return len(rows)
