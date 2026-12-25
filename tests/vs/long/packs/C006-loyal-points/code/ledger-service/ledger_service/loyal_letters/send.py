"""The nightly run: a letter to each account that has none for this month."""
import logging

from ledger_service.loyal_letters import store

log = logging.getLogger("letters")


def take(conn, message):
    """message: ref, account, kind, points (below zero when they go off) and day."""
    with conn:
        conn.execute("INSERT OR IGNORE INTO moves VALUES (?, ?, ?, ?, ?)", (
            message["ref"], message["account"], message["kind"], message["points"], message["day"]))


def run(conn, day):
    """Returns the ids of the letters."""
    made = []
    with conn:
        rows = conn.execute("SELECT account, SUM(points) AS points FROM moves WHERE day < ? AND account NOT IN "
                            "(SELECT account FROM letters WHERE month = ?) GROUP BY account ORDER BY account",
                            (day, day[:7])).fetchall()
        for row in rows:
            ident = store.next_id(conn, "letters", "LM")
            conn.execute("INSERT INTO letters VALUES (?, ?, ?, ?, ?)", (ident, row["account"], day[:7], row["points"], day))
            made.append(ident)
    return made
