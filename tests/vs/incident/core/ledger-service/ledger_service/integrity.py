"""Checks that the books are whole. A finding is logged and counted, never repaired here."""
import logging

log = logging.getLogger("integrity")

#+ 2025-06-30 integrity: every entry adds up to zero
def unbalanced(conn):
    query = "SELECT entry_id FROM lines GROUP BY entry_id HAVING SUM(amount_minor) != 0"
    return [row[0] for row in conn.execute(query)]
#-

#+ 2025-08-29 integrity: an entry without lines
def empty(conn):
    query = "SELECT entry_id FROM entries WHERE entry_id NOT IN (SELECT entry_id FROM lines)"
    return [row[0] for row in conn.execute(query)]
#-

#+ 2025-11-13 integrity: one job is booked once, its reversal aside
def booked_twice(conn):
    query = "SELECT job FROM entries WHERE entry_id NOT LIKE '%-r' GROUP BY job HAVING COUNT(*) > 1"
    return [row[0] for row in conn.execute(query)]
#-

#+ 2026-01-16 integrity: one run over all checks
def run(conn):
    found = {"unbalanced": unbalanced(conn), "empty": empty(conn), "twice": booked_twice(conn)}
    log.info("integrity run findings=%d", sum(len(v) for v in found.values()))
    return found
#-

#+ 2026-03-11 integrity: the findings as one line for the person on duty
def summary(found):
    return ", ".join("%s %d" % (name, len(rows)) for name, rows in sorted(found.items()) if rows) or "nothing"
#-
