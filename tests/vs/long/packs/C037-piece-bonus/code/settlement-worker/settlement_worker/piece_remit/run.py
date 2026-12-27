"""The nightly run: a line for each slip of the pay that has none."""
import logging

from settlement_worker.piece_remit import route, store

log = logging.getLogger("run")


def run(conn, pay, day):
    """Returns the ids of the lines it made."""
    done = {row["slip"] for row in conn.execute("SELECT slip FROM lines")}
    made = []
    for slip in pay.execute("SELECT * FROM slips ORDER BY CAST(substr(id, 4) AS INTEGER)").fetchall():
        if slip["id"] in done:
            continue
        ident, payee = store.next_id(conn), route.payee_of(conn, slip["picker"], slip["day"])
        conn.execute("INSERT INTO lines VALUES (?, ?, ?, ?, ?, ?, 'open', ?, NULL, NULL)",
                     (ident, slip["id"], slip["picker"], slip["day"], payee, slip["cents"], day))
        log.info("line made line=%s slip=%s picker=%s day=%s payee=%s cents=%d", ident, slip["id"], slip["picker"],
                 slip["day"], payee, slip["cents"])
        made.append(ident)
    conn.commit()
    return made
