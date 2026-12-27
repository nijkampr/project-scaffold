"""The nightly run: the contribution on each line of a carrier that is in the fund."""
import logging

log = logging.getLogger("fund")


def run(conn, lines, day, config):
    """Books the contributions of the lines made up to day. Returns how many."""
    made = 0
    with conn:
        for row in lines.execute("SELECT * FROM lines WHERE made_on <= ? ORDER BY CAST(substr(id, 4) AS INTEGER)",
                                 (day,)).fetchall():
            if row["carrier"] not in config["carriers"] or conn.execute(
                    "SELECT 1 FROM contributions WHERE ref = ?", (row["id"],)).fetchone():
                continue
            cents = row["cents"] * config["per_mille"] // 1000
            conn.execute("INSERT INTO contributions VALUES (?, ?, ?, ?, ?, ?, ?)",
                         (row["id"], row["carrier"], row["driver"], row["from_at"], row["day"], cents, day))
            log.info("contribution booked ref=%s carrier=%s cents=%d", row["id"], row["carrier"], cents)
            made += 1
    log.info("fund finished day=%s contributions=%d", day, made)
    return made
