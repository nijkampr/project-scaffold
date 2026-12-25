"""The nightly run: a line for every round that has none yet."""
import logging

log = logging.getLogger("run")


def km_of(conn, round_id):
    """What the van drove on a round, by its reading. None while there is none."""
    row = conn.execute("SELECT km FROM readings WHERE round = ? "
                       "ORDER BY at DESC, id DESC LIMIT 1", (round_id,)).fetchone()
    return row["km"] if row else None


def km_rate(day, rates):
    """What a kilometre of a round of that day is paid."""
    return rates["km_cents_new"] if day >= rates["km_new_from"] else rates["km_cents"]


def next_id(conn):
    return "PL-%d" % conn.execute("SELECT COALESCE(MAX(CAST(substr(id, 4) AS INTEGER)), 0) + 1 FROM lines").fetchone()[0]


def run(conn, day, rates):
    """A line for each round of before day that has a reading and no line. Returns the ids."""
    rows = conn.execute("SELECT r.id, r.day, v.carrier FROM rounds r JOIN vans v ON v.van = r.van WHERE r.day < ? AND "
                        "r.id NOT IN (SELECT round FROM lines) ORDER BY r.day, r.id", (day,)).fetchall()
    made = []
    with conn:
        for row in rows:
            km = km_of(conn, row["id"])
            if km is None:
                continue
            stops = conn.execute("SELECT COUNT(DISTINCT stop) FROM visits WHERE round = ?", (row["id"],)).fetchone()[0]
            cents = stops * rates["stop_cents"] + km * km_rate(row["day"], rates)
            ident = next_id(conn)
            conn.execute("INSERT INTO lines VALUES (?, ?, ?, ?, ?, ?, ?, 'open', ?, NULL, NULL)",
                         (ident, row["id"], row["carrier"], row["day"], stops, km, cents, day))
            log.info("line made line=%s round=%s carrier=%s stops=%d km=%d cents=%d", ident, row["id"], row["carrier"],
                     stops, km, cents)
            made.append(ident)
    log.info("run finished day=%s made=%d", day, len(made))
    return made
