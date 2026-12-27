"""The nightly run: a slip for each shift of the days before that has none."""
import logging

from settlement_worker.piece_pay import amounts, store

log = logging.getLogger("run")


def shift_facts(scans, door, picker, day, rules):
    """(points, reported pieces) of a shift, from the two stores of the checkout."""
    picks = scans.execute("SELECT pieces, zone FROM picks WHERE picker = ? AND day = ?", (picker, day)).fetchall()
    errors = door.execute("SELECT SUM(pieces) FROM errors WHERE picker = ? AND day = ?", (picker, day)).fetchone()[0]
    return amounts.points_of(picks, rules), errors or 0


def run(conn, scans, door, day, rules):
    """Returns the ids of the slips it made."""
    done = {(row["picker"], row["day"]) for row in conn.execute("SELECT picker, day FROM slips")}
    made = []
    for shift in scans.execute("SELECT picker, day FROM shifts WHERE day < ? ORDER BY day, picker", (day,)).fetchall():
        if (shift["picker"], shift["day"]) in done:
            continue
        points, errors = shift_facts(scans, door, shift["picker"], shift["day"], rules)
        ident, cents = store.next_id(conn), amounts.cents_of(points, errors, rules)
        conn.execute("INSERT INTO slips VALUES (?, ?, ?, ?, ?, ?, 'open', ?, NULL, NULL)",
                     (ident, shift["picker"], shift["day"], points, errors, cents, day))
        log.info("slip made slip=%s picker=%s day=%s points=%d errors=%d cents=%d", ident, shift["picker"], shift["day"],
                 points, errors, cents)
        made.append(ident)
    conn.commit()
    return made
