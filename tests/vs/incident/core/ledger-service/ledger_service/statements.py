"""The lines of one merchant for a month, with a running balance."""
import logging

log = logging.getLogger("statements")

#+ 2025-05-23 statements: the lines of a merchant in booking order
def lines(conn, merchant):
    query = ("SELECT entries.entry_id, entries.job, lines.amount_minor FROM lines JOIN entries ON "
             "entries.entry_id = lines.entry_id WHERE lines.account = ? ORDER BY entries.rowid")
    return [tuple(row) for row in conn.execute(query, ("merchant:" + merchant,))]
#-

#+ 2025-07-11 statements: a running balance
def running(found, opening=0):
    total, result = opening, []
    for entry_id, job, amount_minor in found:
        total -= amount_minor
        result.append((entry_id, job, -amount_minor, total))
    return result
#-

#+ 2025-12-05 statements: the statement as text
def render(merchant, rows):
    log.info("statement rendered merchant=%s rows=%d", merchant, len(rows))
    head = "entry;job;amount_minor;balance_minor"
    return "\n".join([head] + ["%s;%s;%d;%d" % row for row in rows]) + "\n"
#-

#+ 2026-03-09 statements: the closing balance
def closing(rows, opening=0):
    return rows[-1][3] if rows else opening
#-
