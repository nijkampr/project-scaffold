"""The nightly run: a charge for each visit of the day before at which a customer was refused."""
import datetime as dt
import logging

log = logging.getLogger("charge")


def run(conn, door, day, cents):
    """door: the store of the door. cents: what the setting of the host says, 0 for none."""
    before = (dt.date.fromisoformat(day) - dt.timedelta(days=1)).isoformat()
    rows = door.execute("SELECT d.* FROM drops d JOIN checks c ON c.drop_id = d.id WHERE d.day = ? AND c.result = 'refused' "
                        "AND c.by != 'close' ORDER BY d.id", (before,)).fetchall()
    made = []
    with conn:
        for drop in rows if cents else []:
            number = conn.execute("SELECT COALESCE(MAX(CAST(substr(id, 4) AS INTEGER)), 0) FROM charges").fetchone()[0]
            made.append("AF-%d" % (number + 1))
            conn.execute("INSERT INTO charges VALUES (?, ?, ?, ?, ?, ?, 'open', NULL)",
                         (made[-1], drop["id"], drop["order_no"], drop["customer"], cents, day))
            log.info("charged charge=%s drop=%s order=%s cents=%d", made[-1], drop["id"], drop["order_no"], cents)
    log.info("run finished made=%d", len(made))
    return made


def collect(conn, day):
    """The debit of a Wednesday."""
    with conn:
        rows = conn.execute("SELECT id FROM charges WHERE state = 'open' ORDER BY id").fetchall()
        for row in rows:
            conn.execute("UPDATE charges SET state = 'collected', collected_on = ? WHERE id = ?", (day, row["id"]))
    return rows
