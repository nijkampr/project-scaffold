"""The nightly count of the income per hall."""
import logging

log = logging.getLogger("count")


def run(conn, day):
    """Counts what came in before day. Returns how many lines."""
    made = 0
    with conn:
        rows = conn.execute("SELECT * FROM messages WHERE day < ? AND msg NOT IN (SELECT msg FROM taken) ORDER BY msg", (day,)).fetchall()
        for row in rows:
            conn.execute("INSERT INTO taken VALUES (?)", (row["msg"],))
            if conn.execute("SELECT 1 FROM figures WHERE order_no = ?", (row["order_no"],)).fetchone():
                log.info("duplicate skipped msg=%s source=%s order=%s", row["msg"], row["source"], row["order_no"])
                continue
            cents = row["cents"] if row["kind"] == "charge" else -row["cents"]
            conn.execute("INSERT INTO figures VALUES (?, ?, ?, ?, ?)",
                         (row["source"], row["order_no"], row["hall"], cents, day))
            log.info("counted source=%s order=%s hall=%s cents=%d", row["source"], row["order_no"], row["hall"], cents)
            made += 1
    return made
