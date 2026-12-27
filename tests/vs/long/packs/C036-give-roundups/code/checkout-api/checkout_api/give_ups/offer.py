"""The offer on the basket page, and the order that comes of it."""
import logging

log = logging.getLogger("offer")


def month_of(conn, day):
    """The first day of the charity month a day is in."""
    return conn.execute("SELECT first_day FROM months WHERE ? BETWEEN first_day AND last_day", (day,)).fetchone()[0]


def on_screen(conn, moment):
    """The charity on the screen at a moment (UTC, 2026-03-02T14:00:00Z)."""
    return conn.execute("SELECT charity FROM turns WHERE from_at <= ? ORDER BY from_at DESC LIMIT 1", (moment,)).fetchone()[0]


def gift_cents(total_cents):
    """What takes a total up to the next whole euro. A total that is one already gives nothing."""
    return -total_cents % 100


def screen(conn, order, total_cents, at):
    """The customer ticks the box on the basket page. Returns the charity the page shows."""
    charity = on_screen(conn, at)
    log.info("offer ticked order=%s charity=%s total=%d", order, charity, total_cents)
    return charity


def take(conn, message):
    """An order comes in with the box ticked. message: order, shop, total_cents, ticked_at, at, deliver_on."""
    shown = on_screen(conn, message["ticked_at"])
    cents = gift_cents(message["total_cents"])
    with conn:
        conn.execute("INSERT OR IGNORE INTO gifts VALUES (?, ?, ?, 100, ?, NULL, ?, 'ok', ?, ?)", (
            message["order"], message["shop"], shown, message["total_cents"], cents, message["at"],
            message["deliver_on"]))
    log.info("gift kept order=%s charity=%s cents=%d deliver=%s", message["order"], shown, cents, message["deliver_on"])


def cancel(conn, order):
    """An order that is called off before it is delivered gives nothing."""
    with conn:
        conn.execute("UPDATE gifts SET state = 'cancelled' WHERE order_no = ?", (order,))
    log.info("gift cancelled order=%s", order)
