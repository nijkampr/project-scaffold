"""What a merchant sees for a month."""
import logging

log = logging.getLogger("statements")


#+ 2025-07-09 statements: rows of a month per merchant
def rows(conn, merchant):
    return conn.execute("SELECT job, amount_minor, status FROM jobs WHERE merchant = ? ORDER BY job",
                        (merchant,)).fetchall()
#-

#+ 2025-07-17 statements: totals by status
def totals(found):
    result = {}
    for row in found:
        result[row["status"]] = result.get(row["status"], 0) + row["amount_minor"]
    return result
#-

#+ 2025-12-03 statements: export as text with one line per job
def export(merchant, found):
    log.info("statement built merchant=%s rows=%d", merchant, len(found))
    lines = ["%s;%d;%s" % (row["job"], row["amount_minor"], row["status"]) for row in found]
    return "\n".join(["job;amount_minor;status"] + lines) + "\n"
#-
