"""The statement of a week, made on the Monday after it. Safe to run again."""
import datetime
import logging

log = logging.getLogger("statement")


def week_of(day):
    """(Monday, last day) of the week before the week of day."""
    today = datetime.date.fromisoformat(day)
    start = today - datetime.timedelta(days=today.weekday() + 7)
    return start.isoformat(), (start + datetime.timedelta(days=5)).isoformat()


def close(conn, remit, day):
    """A statement for each agency with shifts in the week. Returns the ids."""
    start, last = week_of(day)
    made = []
    lines = remit.execute("SELECT * FROM lines WHERE payee != 'payroll' AND day BETWEEN ? AND ? ORDER BY payee, day, picker",
                          (start, last)).fetchall()
    for agency in sorted({row["payee"] for row in lines}):
        ident = "ST-%s-%s" % (agency, start.replace("-", ""))
        if conn.execute("SELECT 1 FROM statements WHERE id = ?", (ident,)).fetchone():
            continue
        mine = [row for row in lines if row["payee"] == agency]
        cents = sum(row["cents"] for row in mine)
        conn.execute("INSERT INTO statements VALUES (?, ?, ?, ?, ?)", (ident, agency, start, cents, day))
        conn.executemany("INSERT INTO stated VALUES (?, ?, ?, ?, ?)",
                         [(ident, row["id"], row["picker"], row["day"], row["cents"]) for row in mine])
        log.info("statement made statement=%s agency=%s lines=%d cents=%d", ident, agency, len(mine), cents)
        made.append(ident)
    conn.commit()
    return made
