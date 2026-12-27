"""The nightly run: a stint for every clock-in and the clock-out that goes with it."""
import logging

from checkout_api.shift_clocks import store

log = logging.getLogger("close")


def run(conn, day):
    """Pairs the taps of before day that are in no stint. Returns the ids of the stints it made."""
    made, began = [], {}
    rows = conn.execute("SELECT * FROM taps WHERE stint IS NULL AND at < ? ORDER BY at, id", (day,)).fetchall()
    with conn:
        for tap in rows:
            driver = tap["name"]
            if not driver:
                continue
            if tap["kind"] == "in":
                began[driver] = tap
                continue
            first = began.pop(driver, None)
            if first is not None:
                made.append(_add(conn, driver, first, tap))
    log.info("close finished day=%s stints=%d", day, len(made))
    return made


def _add(conn, driver, first, last):
    ident = store.next_id(conn)
    conn.execute("INSERT INTO stints VALUES (?, ?, ?, ?, ?, 'ok', 'taps')",
                 (ident, driver, first["at"][:10], first["at"], last["at"]))
    conn.execute("UPDATE taps SET stint = ? WHERE id IN (?, ?)", (ident, first["id"], last["id"]))
    log.info("stint made stint=%s driver=%s start=%s end=%s", ident, driver, first["at"], last["at"])
    return ident
