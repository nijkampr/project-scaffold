"""The nightly count of the packs that were thrown out."""
import logging

log = logging.getLogger("count")


def run(conn, day):
    """Counts the reports of a day, one figure for each lot. Returns how many lots."""
    rows = conn.execute("SELECT * FROM reports WHERE substr(at, 1, 10) = ? ORDER BY at, id", (day,)).fetchall()
    last = {row["lot"]: row for row in rows}
    with conn:
        for lot, row in sorted(last.items()):
            conn.execute("INSERT OR REPLACE INTO waste VALUES (?, ?, ?, ?)", (lot, day, row["hall"], row["packs"]))
            log.info("waste counted lot=%s day=%s packs=%d", lot, day, row["packs"])
    log.info("run finished lots=%d", len(last))
    return len(last)
