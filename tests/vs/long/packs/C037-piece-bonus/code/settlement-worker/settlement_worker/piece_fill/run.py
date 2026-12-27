"""The nightly run: what each filler earned on the days before."""
import logging

log = logging.getLogger("run")


def run(conn, day, cents):
    """cents: {zone: cents a case}. Returns how many shifts it priced."""
    rows = conn.execute("SELECT s.filler, s.day, s.zone, SUM(c.cases) AS cases FROM shifts s JOIN cases c "
                        "ON c.filler = s.filler AND c.day = s.day WHERE s.day < ? AND NOT EXISTS (SELECT 1 FROM pay p "
                        "WHERE p.filler = s.filler AND p.day = s.day) GROUP BY s.filler, s.day ORDER BY s.day, s.filler",
                        (day,)).fetchall()
    for row in rows:
        conn.execute("INSERT INTO pay VALUES (?, ?, ?, ?, ?)",
                     (row["filler"], row["day"], row["zone"], row["cases"], row["cases"] * cents[row["zone"]]))
        log.info("filler priced filler=%s day=%s zone=%s cases=%d", row["filler"], row["day"], row["zone"], row["cases"])
    conn.commit()
    return len(rows)
