"""The nightly run: a credit for every arrival that has none yet."""
import logging

log = logging.getLogger("credit")
CENTS = 850


def run(conn, day):
    """Credits the arrivals of before day. Returns the rows it made."""
    row = conn.execute("SELECT value FROM position WHERE name = 'credit'").fetchone()
    last = row["value"] if row else 0
    rows = conn.execute("SELECT * FROM arrivals WHERE number > ? AND at < ? ORDER BY number", (last, day)).fetchall()
    with conn:
        for row in rows:
            conn.execute("INSERT INTO credits VALUES (?, ?, ?, ?, ?)",
                         ("PC-" + row["id"][3:], row["id"], row["carrier"], row["pallets"] * CENTS, day))
            log.info("credit made credit=PC-%s arrival=%s carrier=%s cents=%d", row["id"][3:], row["id"], row["carrier"],
                     row["pallets"] * CENTS)
        if rows:
            conn.execute("INSERT OR REPLACE INTO position VALUES ('credit', ?)", (rows[-1]["number"],))
    return conn.execute("SELECT * FROM credits WHERE day = ? ORDER BY id", (day,)).fetchall()
