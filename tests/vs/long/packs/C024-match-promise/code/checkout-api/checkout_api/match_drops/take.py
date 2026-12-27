"""A hand-over as the phone of the driver sends it: {"msg": "HM-1", "order": "TM1", "round": "R-20260131-A",
"at": "2026-01-31T08:12:00Z", "articles": [{"article": "GA-1", "units": 2}]}"""
import logging

log = logging.getLogger("take")


def take(conn, message):
    """Keeps what was handed over, with the day of it. Returns how many lines were new."""
    day, made = message["at"][:10], 0
    with conn:
        for line in message["articles"]:
            done = conn.execute("INSERT INTO handovers VALUES (?, ?, ?, ?, ?)", (
                message["msg"], message["order"], line["article"], line["units"], day))
            made += done.rowcount
    log.info("handed over msg=%s order=%s round=%s articles=%d", message["msg"], message["order"], message["round"],
             len(message["articles"]))
    return made
