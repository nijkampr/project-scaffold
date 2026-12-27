"""A letter for each customer and week that is over."""
import datetime as dt
import logging

log = logging.getLogger("write")


def monday(day):
    date = dt.date.fromisoformat(day[:10])
    return (date - dt.timedelta(days=date.weekday())).isoformat()


def run(conn, day):
    """Writes the letters of the weeks before the week of day that have none. Returns the ids."""
    totals = {}
    for row in conn.execute("SELECT * FROM payouts WHERE state = 'sent' AND paid_on < ? ORDER BY id", (monday(day),)):
        key = (monday(row["paid_on"]), row["customer"])
        totals[key] = totals.get(key, 0) + row["cents"]
    made = []
    with conn:
        for (week, customer), cents in sorted(totals.items()):
            ident = "LT-%s-%s" % (week.replace("-", ""), customer)
            if conn.execute("INSERT OR IGNORE INTO letters VALUES (?, ?, ?, ?)", (ident, customer, week, cents)).rowcount:
                log.info("letter written letter=%s cents=%d", ident, cents)
                made.append(ident)
    return made
