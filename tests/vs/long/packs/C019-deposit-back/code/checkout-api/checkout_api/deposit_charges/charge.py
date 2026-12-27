"""The nightly run: the deposit on what the vans delivered."""
import logging

from checkout_api.deposit_charges import store

log = logging.getLogger("charge")


def cents_of(conn, report, rates):
    """The deposit on the lines of one delivery report. rates: {kind: cents a bottle or can}."""
    rows = conn.execute("SELECT l.qty, p.kind, p.containers FROM drop_lines l JOIN products p USING (sku) "
                        "WHERE l.report = ?", (report,)).fetchall()
    return sum(row["qty"] * row["containers"] * rates.get(row["kind"], 0) for row in rows)


def run(conn, day, rates):
    """Charges what was delivered before day and has no charge yet. Returns the rows it made."""
    rows = conn.execute("SELECT * FROM drops d WHERE at < ? AND report NOT IN (SELECT report FROM charges) "
                        "AND NOT EXISTS (SELECT 1 FROM waived w WHERE w.order_no = d.order_no AND w.drop_no = d.drop_no) "
                        "ORDER BY at, report", (day,)).fetchall()
    made = []
    with conn:
        for row in rows:
            cents = cents_of(conn, row["report"], rates)
            if not cents:
                continue
            ident = store.next_id(conn)
            conn.execute("INSERT INTO charges VALUES (?, ?, ?, ?, ?, ?, ?)",
                         (ident, row["report"], row["order_no"], row["drop_no"], row["customer"], cents, day))
            log.info("charged charge=%s order=%s drop=%d cents=%d", ident, row["order_no"], row["drop_no"], cents)
            made.append(ident)
    log.info("run finished made=%d", len(made))
    return [conn.execute("SELECT * FROM charges WHERE id = ?", (ident,)).fetchone() for ident in made]
