"""The transfer: the open credits."""
import logging

log = logging.getLogger("send")


def send(conn, room, day):
    """Returns (credits, cents) sent."""
    credits = room.execute("SELECT * FROM credits WHERE state = 'open' ORDER BY id").fetchall()
    sums = {}
    for row in credits:
        sums[row["staff"]] = sums.get(row["staff"], 0) + row["cents"]
    with conn, room:
        for staff, cents in sorted(sums.items()):
            conn.execute("INSERT OR IGNORE INTO payments VALUES (?, ?, ?)", (staff, day, cents))
        room.executemany("UPDATE credits SET state = 'paid', paid_on = ? WHERE id = ?", [(day, row["id"]) for row in credits])
    total = sum(sums.values())
    log.info("transfer sent day=%s credits=%d people=%d cents=%d", day, len(credits), len(sums), total)
    return len(credits), total
