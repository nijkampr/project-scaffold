"""Orders and reports as they come in."""
import logging

log = logging.getLogger("feed")


def order(conn, order_no, lines):
    """lines: (article, name, pieces, cents each) as they were charged."""
    with conn:
        conn.executemany("INSERT OR IGNORE INTO lines VALUES (?, ?, ?, ?, ?)",
                         [(order_no,) + tuple(line) for line in lines])


def take(conn, message):
    """A report: report, order, article, name, pieces and at."""
    with conn:
        conn.execute("INSERT OR IGNORE INTO reports VALUES (?, ?, ?, ?, ?)", (
            message["report"], message["order"], message["name"], message["pieces"], message["at"][:10]))
    log.info("report taken report=%s order=%s article=%s name=%s pieces=%d", message["report"], message["order"],
             message["article"], message["name"], message["pieces"])
