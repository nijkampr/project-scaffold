"""Tax per market for a period."""
import logging

log = logging.getLogger("taxreport")

#+ 2025-10-08 export: tax per market for the return
def per_market(conn):
    query = "SELECT account, -SUM(amount_minor) FROM lines WHERE account LIKE 'tax:%' GROUP BY account"
    found = {row[0].split(":", 1)[1]: row[1] for row in conn.execute(query)}
    log.info("tax report markets=%d", len(found))
    return found
#-

#+ 2026-01-09 export: the return wants whole units, rounded down
def whole_units(found):
    return {market: value // 100 for market, value in found.items()}
#-
