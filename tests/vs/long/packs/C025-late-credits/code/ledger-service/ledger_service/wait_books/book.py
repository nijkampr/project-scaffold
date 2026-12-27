"""What is handed in, and the nightly booking of it."""
import logging

from ledger_service.wait_books import store

log = logging.getLogger("books")
SIGN = {"credit": -1, "charge": 1}  # a shop pays its credits, a carrier owes its charges


def hand_in(conn, message):
    """message: ref (a credit or a charge), kind, account, cents, day and who sends it."""
    with conn:
        conn.execute("INSERT INTO incoming (ref, kind, account, cents, day) VALUES (?, ?, ?, ?, ?)", (
            message["ref"], message["kind"], message["account"], message["cents"], message["day"]))
        log.info("handed in ref=%s kind=%s account=%s cents=%d who=%s", message["ref"], message["kind"],
                 message["account"], message["cents"], message.get("who", "run"))


def run(conn, day):
    """Brings the entries of each ref up to what was last handed in. Returns the ids of the entries it made."""
    made = []
    with conn:
        rows = conn.execute("SELECT * FROM incoming WHERE seq IN (SELECT MAX(seq) FROM incoming GROUP BY ref) "
                            "ORDER BY seq").fetchall()
        for row in rows:
            cents = SIGN[row["kind"]] * row["cents"]
            have = conn.execute("SELECT MIN(id) AS first, SUM(cents) AS cents FROM entries WHERE ref = ?",
                                (row["ref"],)).fetchone()
            if have["first"] is None:
                made.append(store.add(conn, row["account"], row["kind"], row["ref"], cents, day))
            elif have["cents"] != cents:
                cents -= have["cents"]
                made.append(store.add(conn, row["account"], "correction", row["ref"], cents, day, have["first"]))
            else:
                continue
            log.info("entry booked entry=%s kind=%s ref=%s account=%s cents=%d", made[-1], row["kind"], row["ref"],
                     row["account"], cents)
    return made
