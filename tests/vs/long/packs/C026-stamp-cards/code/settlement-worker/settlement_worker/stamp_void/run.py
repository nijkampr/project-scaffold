"""The nightly run: the stamps of cancelled orders come off."""
import logging

from settlement_worker.stamp_void import store

log = logging.getLogger("run")


def filling(conn, account):
    return conn.execute("SELECT * FROM cards WHERE account = ? AND state = 'open' ORDER BY id DESC LIMIT 1",
                        (account,)).fetchone()


def take(conn, buy, card, stamps, day, order_no):
    have = conn.execute("SELECT stamps FROM cards WHERE id = ?", (card,)).fetchone()["stamps"]
    stamps = min(stamps, have)
    conn.execute("UPDATE cards SET stamps = ?, state = 'open', full_on = NULL WHERE id = ?", (have - stamps, card))
    conn.execute("INSERT INTO taken VALUES (?, ?, ?, ?, ?)", (store.next_take(conn), buy, card, stamps, day))
    log.info("stamps taken buy=%s order=%s card=%s stamps=%d", buy, order_no, card, stamps)


def run(conn, day):
    """Handles the cancellations of before day whose buys have nothing taken yet. Returns the buys."""
    done = []
    rows = conn.execute("SELECT b.*, c.day AS cancelled FROM cancels c JOIN buys b USING (order_no) WHERE c.day < ? "
                        "AND b.id NOT IN (SELECT buy FROM taken) ORDER BY b.id", (day,)).fetchall()
    with conn:
        for row in rows:
            for part in conn.execute("SELECT * FROM parts WHERE buy = ? ORDER BY card", (row["id"],)).fetchall():
                card = conn.execute("SELECT * FROM cards WHERE id = ?", (part["card"],)).fetchone()
                if card["state"] in ("used", "cashed"):  # that money is gone: the card that is filling
                    card = filling(conn, row["account"])
                if card is None:
                    log.info("no card to take from buy=%s order=%s", row["id"], row["order_no"])
                    continue
                take(conn, row["id"], card["id"], part["stamps"], day, row["order_no"])
            done.append(row["id"])
    log.info("run finished cancelled=%d", len(rows))
    return done
