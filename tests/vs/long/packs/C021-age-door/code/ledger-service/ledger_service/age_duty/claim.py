"""The nightly run: a claim for every bottle of drink that is back."""
import logging

log = logging.getLogger("claim")


def duty(row, rates):
    """Cents of duty on a returned line. rates: cents a litre, per kind."""
    return row["contents"] * row["qty"] * rates[row["kind"]] // 100


def run(conn, day, rates):
    made = []
    rows = conn.execute("SELECT * FROM returned WHERE day < ? AND id NOT IN (SELECT returned FROM claims) ORDER BY id",
                        (day,)).fetchall()
    with conn:
        for row in rows:
            if row["kind"] not in rates:
                continue
            number = conn.execute("SELECT COALESCE(MAX(CAST(substr(id, 4) AS INTEGER)), 0) FROM claims").fetchone()[0]
            made.append("AD-%d" % (number + 1))
            cents = duty(row, rates)
            conn.execute("INSERT INTO claims VALUES (?, ?, ?, ?, ?, 'open')", (made[-1], row["id"], row["drop_id"], cents, day))
            log.info("claim made claim=%s drop=%s sku=%s qty=%d contents=%d cents=%d", made[-1], row["drop_id"], row["sku"],
                     row["qty"], row["contents"], cents)
    log.info("run finished made=%d", len(made))
    return made


def file(conn, day):
    """The filing of a Monday: what is open goes to the tax office."""
    with conn:
        rows = conn.execute("SELECT id FROM claims WHERE state = 'open' ORDER BY id").fetchall()
        for row in rows:
            conn.execute("UPDATE claims SET state = 'filed' WHERE id = ?", (row["id"],))
    log.info("filed day=%s claims=%d", day, len(rows))
    return rows
