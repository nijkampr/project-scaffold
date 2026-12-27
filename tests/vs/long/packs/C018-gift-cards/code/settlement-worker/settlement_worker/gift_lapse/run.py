"""The nightly run: what is left on a card a year after it was sold is ours."""
import datetime as dt
import logging

from . import store

log = logging.getLogger("run")
DAYS = 365


def run(conn, cards, day):
    """conn: our store. cards: the store of the accounts of the cards, to read. Returns the ids of the lapses."""
    cutoff = (dt.date.fromisoformat(day) - dt.timedelta(days=DAYS)).isoformat()
    made = []
    done = {row["card"] for row in conn.execute("SELECT card FROM lapses WHERE state = 'done'")}
    rows = cards.execute("SELECT c.id, SUM(m.cents) AS cents FROM cards c JOIN moves m ON m.card = c.id "
                         "WHERE "
                         "c.sold_on <= ? GROUP BY c.id HAVING SUM(m.cents) > 0 ORDER BY c.id", (cutoff,)).fetchall()
    with conn:
        for row in rows:
            if row["id"] in done:
                continue
            ident = store.next_id(conn)
            conn.execute("INSERT INTO lapses VALUES (?, ?, ?, ?, 'done')", (ident, row["id"], row["cents"], day))
            log.info("lapsed lapse=%s card=%s cents=%d", ident, row["id"], row["cents"])
            made.append(ident)
    return made
