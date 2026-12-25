"""The breaks of a day, put on the plan the evening before."""
import logging

log = logging.getLogger("breaks")


def place_of(conn, round_id, limit):
    """The stop of a round after which the break goes, 0 for before the first one, None when none is needed."""
    driven = last = 0
    for stop in conn.execute("SELECT seq, leg_minutes FROM stops WHERE round = ? ORDER BY seq", (round_id,)):
        if driven + stop["leg_minutes"] > limit:
            return last
        driven, last = driven + stop["leg_minutes"], stop["seq"]
    return None


def run(conn, day, limit=270, minutes=30):
    """A break for each driver of a day who would drive too long. Returns the rounds that got one."""
    made = []
    drivers = [row["driver"] for row in conn.execute("SELECT DISTINCT driver FROM rounds WHERE day = ? ORDER BY driver",
                                                     (day,))]
    with conn:
        for driver in drivers:
            row = conn.execute("SELECT id FROM rounds WHERE driver = ? AND day = ?", (driver, day)).fetchone()
            if conn.execute("SELECT 1 FROM breaks WHERE round = ?", (row["id"],)).fetchone():
                continue
            after = place_of(conn, row["id"], limit)
            if after is not None:
                conn.execute("INSERT INTO breaks VALUES (?, ?, ?)", (row["id"], after, minutes))
                log.info("break planned round=%s driver=%s after=%d minutes=%d", row["id"], driver, after, minutes)
                made.append(row["id"])
    log.info("breaks done day=%s drivers=%d breaks=%d", day, len(drivers), len(made))
    return made
