"""A card that is sold: in the web shop, to a company, or at the counter of a shop."""
import logging

log = logging.getLogger("sale")


def take(conn, message):
    """message: {"card", "seller", "buyer", "face", "paid", "at"}. Returns False for a card that is known."""
    if conn.execute("SELECT 1 FROM sales WHERE card = ?", (message["card"],)).fetchone():
        return False
    with conn:
        conn.execute("INSERT INTO sales VALUES (?, ?, ?, ?, ?, ?)", (
            message["card"], message["seller"], message["buyer"], message["face"], message["paid"], message["at"][:10]))
    log.info("card sold card=%s seller=%s buyer=%s face=%d paid=%d", message["card"], message["seller"], message["buyer"],
             message["face"], message["paid"])
    return True
