"""A credit note of a carrier, as it arrives."""
import logging

log = logging.getLogger("intake")


def take(conn, message):
    """message: credit, claim, carrier, cents, day, via and reason. Returns the credit, or None when it was here."""
    if conn.execute("SELECT 1 FROM credits WHERE id = ?", (message["credit"],)).fetchone():
        return None
    with conn:
        conn.execute("INSERT INTO credits VALUES (?, ?, ?, ?, ?, ?, ?)", (
            message["credit"], message["claim"], message["carrier"], message["cents"], message["day"], message["via"],
            message["reason"]))
    log.info("credit taken credit=%s claim=%s carrier=%s cents=%d via=%s", message["credit"], message["claim"],
             message["carrier"], message["cents"], message["via"])
    return message["credit"]
