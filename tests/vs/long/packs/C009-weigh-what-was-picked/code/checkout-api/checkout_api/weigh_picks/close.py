"""The end of a picking day: a voucher for every line that came well short."""
import logging

from checkout_api.weigh_picks import store

log = logging.getLogger("close")


def short_lines(conn, day, permille):
    """The lines weighed on a day with less than so many thousandths of what was asked, and no voucher yet."""
    return conn.execute(
        "SELECT l.id, l.order_no, SUM(r.grams) AS weighed, l.grams AS asked FROM lines l JOIN readings r ON r.line = l.id "
        "WHERE substr(r.at, 1, 10) = ? AND l.id NOT IN (SELECT line FROM vouchers) GROUP BY l.id "
        "HAVING SUM(r.grams) * 1000 < l.grams * ? ORDER BY l.id", (day, permille)).fetchall()


def run(conn, day, permille, cents):
    """Gives the vouchers of a day. Returns their ids."""
    made = []
    with conn:
        for row in short_lines(conn, day, permille):
            ident = store.next_voucher(conn)
            conn.execute("INSERT INTO vouchers VALUES (?, ?, ?, ?, 'open', ?, 'close')",
                         (ident, row["id"], row["order_no"], cents, day))
            log.info("voucher given voucher=%s line=%s weighed=%d asked=%d cents=%d", ident, row["id"], row["weighed"],
                     row["asked"], cents)
            made.append(ident)
    log.info("day closed day=%s short=%d", day, len(made))
    return made
