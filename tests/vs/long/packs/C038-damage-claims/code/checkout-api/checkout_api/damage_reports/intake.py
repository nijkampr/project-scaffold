"""The messages of the handhelds. A stop with everything whole only leaves a line."""
import logging

log = logging.getLogger("intake")


def in_time(message):
    """A report from the door is there at once. Nothing to judge."""
    return 1


def stop(conn, message):
    """message of a stop: order, carrier and damaged (the reports, none for a stop where all is well)."""
    if not message.get("damaged"):
        log.info("delivered whole order=%s carrier=%s", message["order"], message["carrier"])
        return []
    return [take(conn, one) for one in message["damaged"]]


def take(conn, message):
    """message: report, order, carrier, article, name, pieces, kind, source, delivered_at and at. Returns the report, or
    None for a message that was taken before."""
    if conn.execute("SELECT 1 FROM reports WHERE id = ?", (message["report"],)).fetchone():
        return None
    ok = in_time(message)
    with conn:
        conn.execute("INSERT INTO reports VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)", (
            message["report"], message["order"], message["carrier"], message["name"], message["pieces"], message["kind"],
            message["source"], message["delivered_at"], message["at"], ok))
    log.info("report taken report=%s order=%s carrier=%s article=%s pieces=%d kind=%s source=%s in_time=%d",
             message["report"], message["order"], message["carrier"], message["article"], message["pieces"],
             message["kind"], message["source"], ok)
    return message["report"]
