"""A message that failed is tried again on the next nights."""
import logging

from settlement_worker.label_batches import send

log = logging.getLogger("retry")


def run(conn, day, nights):
    """Sends again what failed before this evening, up to nights times. Returns the ids of the new messages."""
    rows = conn.execute(
        "SELECT * FROM sends s WHERE state = 'failed' AND state_at < ? AND attempt <= ? AND NOT EXISTS (SELECT 1 FROM sends t "
        "WHERE t.shop = s.shop AND t.change = s.change AND t.attempt > s.attempt) ORDER BY msg",
        (day + "T22:00:00Z", nights)).fetchall()
    made = []
    with conn:
        for row in rows:
            holds = send.holding(conn, row["sku"], day + "T22:30:00Z")
            if holds is not None and holds["id"] != row["change"]:
                continue  # a later price has taken its place
            made.append(send.post(conn, row["shop"], dict(row, id=row["change"]), row["show_from"], day + "T22:30:00Z",
                                  row["attempt"] + 1))
    log.info("retry finished day=%s messages=%d", day, len(made))
    return made
