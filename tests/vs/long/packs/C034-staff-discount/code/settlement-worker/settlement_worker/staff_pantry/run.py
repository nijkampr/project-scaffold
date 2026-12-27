"""The nightly run: what came back of a team order goes back into the budget of its shop."""
import logging

log = logging.getLogger("run")


def run(conn, day):
    """Returns how many give-backs it made."""
    made = 0
    rows = conn.execute("SELECT r.*, o.shop FROM returns r JOIN orders o USING (order_no) WHERE r.at < ? AND r.id NOT IN "
                        "(SELECT return_id FROM givebacks) ORDER BY r.at, r.id", (day,)).fetchall()
    with conn:
        for row in rows:
            conn.execute("INSERT INTO givebacks VALUES (?, ?, ?, ?, ?)",
                         (row["id"], row["order_no"], row["shop"], row["cents"], day))
            log.info("team return counted return=%s order=%s shop=%s cents=%d", row["id"], row["order_no"], row["shop"],
                     row["cents"])
            made += 1
    log.info("run finished day=%s givebacks=%d", day, made)
    return made
