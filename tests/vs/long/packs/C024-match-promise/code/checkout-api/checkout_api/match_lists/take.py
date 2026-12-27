"""A list comes in as a rival sends it: {"list": 5012, "rival": "dirkzwager", "day": "2026-01-31", "lines": [...]}. Each line
names one of our articles, the size of the rival's pack and its price."""
import logging

log = logging.getLogger("take")


def take(conn, message, rivals):
    """Puts the lines of a list of a listed rival in offers. Returns how many were new."""
    if message["rival"] not in rivals:
        log.info("list left list=%d rival=%s reason=not_listed", message["list"], message["rival"])
        return 0
    lines, made = message["lines"], 0
    with conn:
        for line in lines:
            done = conn.execute("INSERT OR IGNORE INTO offers VALUES (?, ?, ?, ?, ?, NULL)", (
                message["list"], message["rival"], message["day"], line["article"], line["cents"]))
            made += done.rowcount
            log.info("line taken list=%d rival=%s article=%s pack=%d cents=%d", message["list"], message["rival"],
                     line["article"], line["pack"], line["cents"])
    log.info("list done list=%d lines=%d taken=%d", message["list"], len(lines), made)
    return made
