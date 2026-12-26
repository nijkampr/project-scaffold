"""The nightly run: what is a year old lapses."""
import datetime as dt
import logging

from settlement_worker.loyal_expiry import store

log = logging.getLogger("lapse")


def run(conn, day, days=365):
    """Lapses what is left of each lot of a day or before. Returns the ids of the lapses."""
    cutoff = (dt.date.fromisoformat(day) - dt.timedelta(days=days)).isoformat()
    made = []
    with conn:
        rows = conn.execute("SELECT * FROM lots WHERE added_on <= ? AND points > used AND id NOT IN (SELECT lot FROM lapses) "
                            "ORDER BY id", (cutoff,)).fetchall()
        for row in rows:
            ident = store.next_id(conn, "lapses", "LP")
            conn.execute("INSERT INTO lapses VALUES (?, ?, ?, ?)", (ident, row["id"], row["points"] - row["used"], day))
            log.info("points lapsed lapse=%s lot=%s account=%s points=%d", ident, row["id"], row["account"],
                     row["points"] - row["used"])
            made.append(ident)
    log.info("lapse run finished cutoff=%s made=%d", cutoff, len(made))
    return made
