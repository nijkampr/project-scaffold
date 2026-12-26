"""On the first of a month: the rebate over the month before."""
import datetime as dt
import logging

log = logging.getLogger("rebate")
FROM_CENTS, PERCENT = 50000, 2


def month_before(day):
    date = dt.date.fromisoformat(day)
    return date.replace(year=date.year - (date.month == 1), month=date.month - 1 or 12).isoformat()


def run(conn, day):
    """Returns the accounts that got a rebate. Does nothing but on the first of a month."""
    if day[8:10] != "01":
        return []
    start, made = month_before(day), []
    with conn:
        rows = conn.execute("SELECT account, SUM(cents) AS turnover FROM deliveries WHERE delivered_on >= ? AND delivered_on < ? "
                            "GROUP BY account ORDER BY account", (start, day)).fetchall()
        for row in rows:
            if row["turnover"] < FROM_CENTS:
                continue
            cents = row["turnover"] * PERCENT // 100
            if conn.execute("INSERT OR IGNORE INTO rebates VALUES (?, ?, ?, ?)",
                            (row["account"], start[:7], row["turnover"], cents)).rowcount:
                log.info("rebate given account=%s month=%s turnover=%d cents=%d", row["account"], start[:7], row["turnover"], cents)
                made.append(row["account"])
    return made
