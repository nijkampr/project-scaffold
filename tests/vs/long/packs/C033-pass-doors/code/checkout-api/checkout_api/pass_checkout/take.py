"""The messages that reach the checkout: orders, passes that were sold, households, calls off and deliveries."""
import logging

from checkout_api.pass_checkout import fee

log = logging.getLogger("take")


def order(conn, message, settings):
    row = {"id": message["order"], "member": message["member"], "shop": message["shop"], "placed_at": message["at"],
           "day": message["day"], "goods_cents": message["goods"]}
    cents, pass_id = fee.fee_of(conn, row, settings)
    conn.execute("INSERT INTO orders VALUES (:id, :member, :shop, :placed_at, :day, :goods_cents, :fee, :pass_id, 'placed')",
                 dict(row, fee=cents, pass_id=pass_id))
    log.info("order taken order=%s member=%s shop=%s day=%s goods=%d minimum=%d fee=%d pass=%s", row["id"], row["member"],
             row["shop"], row["day"], row["goods_cents"], settings["minimum_cents"], cents, pass_id or "-")


def bought(conn, message, settings):
    """A pass was sold."""
    conn.execute("INSERT OR IGNORE INTO periods VALUES (?, ?, ?, ?, ?, ?)",
                 (message["pass"], message["member"], message["plan"], message["from"], message["until"], message["at"]))
    log.info("pass taken pass=%s member=%s plan=%s from=%s until=%s screen=%s basket=%s", message["pass"], message["member"],
             message["plan"], message["from"], message["until"], message["screen"], message["basket"] or "-")


def renewed(conn, message, settings):
    """A new period that was paid."""
    conn.execute("INSERT OR IGNORE INTO periods SELECT pass_id, holder, plan, ?, ?, ? FROM periods WHERE pass_id = ? LIMIT 1",
                 (message["from"], message["until"], message["at"], message["pass"]))
    log.info("pass renewed pass=%s from=%s until=%s", message["pass"], message["from"], message["until"])


def cancel(conn, message, settings):
    """The pass runs to the end of the day of the cancel and no further."""
    day = message["at"][:10]
    conn.execute("UPDATE periods SET until_day = MIN(until_day, ?) WHERE pass_id = ?", (day, message["pass"]))
    log.info("pass cancelled pass=%s day=%s", message["pass"], day)


def join(conn, message, settings):
    conn.execute("INSERT OR REPLACE INTO household VALUES (?, ?, ?)", (message["member"], message["pass"], message["at"][:10]))
    log.info("member joined member=%s pass=%s", message["member"], message["pass"])


def call_off(conn, message, settings):
    """The order is not delivered, and all that was paid for it goes back with it."""
    conn.execute("UPDATE orders SET state = 'cancelled' WHERE id = ? AND state = 'placed'", (message["order"],))
    log.info("order called off order=%s", message["order"])


def delivered(conn, message, settings):
    conn.execute("UPDATE orders SET state = 'delivered' WHERE id = ? AND state = 'placed'", (message["order"],))
    log.info("order delivered order=%s", message["order"])


KINDS = {"order": order, "pass": bought, "renewed": renewed, "cancel": cancel, "join": join, "call_off": call_off,
         "delivered": delivered}


def take(conn, message, settings):
    KINDS[message["kind"]](conn, message, settings)
