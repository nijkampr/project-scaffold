"""The nightly run: a line for each round that has none yet."""
import datetime as dt
import logging

log = logging.getLogger("run")


def week_of(day):
    """The Monday of the week a day is in."""
    date = dt.date.fromisoformat(day)
    return (date - dt.timedelta(days=date.weekday())).isoformat()


def contract_of(conn, carrier, day):
    """The contract of a carrier that holds on a day."""
    return conn.execute("SELECT id FROM contracts WHERE carrier = ? AND valid_from <= ? ORDER BY valid_from DESC LIMIT 1",
                        (carrier, day)).fetchone()["id"]


def price_of(conn, day):
    """The price of the week of a day, or None while that week has none."""
    row = conn.execute("SELECT milli FROM prices WHERE week = ?", (week_of(day),)).fetchone()
    return row["milli"] if row else None


def rate_of(conn, carrier, day):
    """Cents a km for a round of that carrier on that day."""
    row = conn.execute("SELECT cents_km FROM bands WHERE contract = ? AND upto_milli >= ? ORDER BY upto_milli LIMIT 1",
                       (contract_of(conn, carrier, day), price_of(conn, day))).fetchone()
    return row["cents_km"]


def run(conn, day):
    """Makes the lines of the rounds before a day. Returns their ids."""
    made = []
    with conn:
        rows = conn.execute("SELECT * FROM rounds WHERE day < ? AND id NOT IN (SELECT round FROM lines) ORDER BY id",
                            (day,)).fetchall()
        for row in rows:
            if price_of(conn, row["day"]) is None:
                log.warning("no price yet round=%s day=%s", row["id"], row["day"])
                continue
            rate = rate_of(conn, row["carrier"], row["day"])
            ident = "FL-" + row["id"].split("-")[1]
            conn.execute("INSERT INTO lines VALUES (?, ?, ?, ?, ?, ?, ?, ?)", (
                ident, row["id"], row["carrier"], row["day"], row["hall"], row["km"], rate, row["km"] * rate))
            log.info("line made line=%s round=%s carrier=%s km=%d cents_km=%d cents=%d", ident, row["id"], row["carrier"],
                     row["km"], rate, row["km"] * rate)
            made.append(ident)
    return made
