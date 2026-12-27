"""The nightly run: a charge for every pass that goes on."""
import datetime as dt
import logging

from settlement_worker.pass_renewals import store

log = logging.getLogger("run")

DAYS = {"month": 30, "year": 365}


def later(day, days):
    return (dt.date.fromisoformat(day) + dt.timedelta(days=days)).isoformat()


def add(conn, row, from_day, how, day, prices):
    ident = store.next_id(conn)
    to_day = later(from_day, DAYS[row["plan"]] - 1)
    conn.execute("INSERT INTO charges VALUES (?, ?, ?, ?, ?, ?, 'open', ?, NULL)",
                 (ident, row["id"], from_day, to_day, prices[row["plan"] + "_cents"], how, day))
    log.info("charge made charge=%s pass=%s how=%s from=%s to=%s cents=%d", ident, row["id"], how, from_day, to_day,
             prices[row["plan"] + "_cents"])
    return ident


def run(conn, day, prices, lead_days):
    """A charge for each pass that runs out within lead_days and has none for its next period. Returns their ids."""
    made = []
    for row in conn.execute("SELECT * FROM passes WHERE renew = 1 AND until_day < ? ORDER BY id",
                            (later(day, lead_days),)).fetchall():
        from_day = later(row["until_day"], 1)
        if conn.execute("SELECT 1 FROM charges WHERE pass_id = ? AND from_day = ?", (row["id"], from_day)).fetchone():
            continue
        made.append(add(conn, row, from_day, "run", day, prices))
    log.info("run finished made=%d", len(made))
    return made
