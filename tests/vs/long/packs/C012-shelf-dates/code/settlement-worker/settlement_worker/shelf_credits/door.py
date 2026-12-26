"""A message of a carrier: what happened at the door with a parcel."""
import logging

log = logging.getLogger("door")


def take(conn, message):
    """Writes one message. message: {msg, parcel, order, result, at}. The day of the drop is the day the parcel was
    left with the customer."""
    with conn:
        conn.execute("INSERT OR IGNORE INTO doors VALUES (?, ?, ?, ?, ?)", (
            message["msg"], message["parcel"], message["order"], message["result"], message["at"]))
        conn.execute("INSERT OR REPLACE INTO drops VALUES (?, ?, ?, ?)", (
            message["parcel"], message["order"], message["at"][:10], message["msg"]))
    log.info("door message taken msg=%s parcel=%s order=%s result=%s", message["msg"], message["parcel"],
             message["order"], message["result"])
