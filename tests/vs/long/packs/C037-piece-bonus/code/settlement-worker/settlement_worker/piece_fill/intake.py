"""A badge at a gate, and a count of cases that were put on the shelves."""
import logging

log = logging.getLogger("intake")


def take(conn, message):
    day = message["at"][:10]
    if message["kind"] == "badge":
        if conn.execute("INSERT OR IGNORE INTO shifts VALUES (?, ?, ?)", (message["filler"], day, message["gate"])).rowcount:
            log.info("filler started msg=%s filler=%s zone=%s", message["msg"], message["filler"], message["gate"])
        else:
            log.info("filler at a gate msg=%s filler=%s gate=%s", message["msg"], message["filler"], message["gate"])
    elif message["kind"] == "cases":
        conn.execute("INSERT OR IGNORE INTO cases VALUES (?, ?, ?, ?)",
                     (message["msg"], message["filler"], day, message["cases"]))
        log.info("cases taken msg=%s filler=%s cases=%d", message["msg"], message["filler"], message["cases"])
