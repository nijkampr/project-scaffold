"""The messages a shopper gets. Sending is left to the mail service."""
import logging

from checkout_api import money

log = logging.getLogger("notify")

#+ 2025-05-05 notifications: a receipt when an order is paid
def receipt(order_id, amount_minor):
    return {"template": "receipt", "order": order_id, "amount": money.display(amount_minor)}
#-

#+ 2025-07-14 notifications: say when an order failed
def failed(order_id):
    return {"template": "failed", "order": order_id}
#-

#+ 2025-09-16 notifications: a refund message carries the amount that was returned
def refunded(order_id, amount_minor):
    return {"template": "refunded", "order": order_id, "amount": money.display(amount_minor)}
#-

#+ 2025-12-15 notifications: one message per order and state
def once(sent, order_id, template):
    key = (order_id, template)
    if key in sent:
        return False
    sent.add(key)
    log.info("message queued template=%s order=%s", template, order_id)
    return True
#-

#+ 2026-03-10 notifications: remind a shopper of a basket left behind
def left_behind(order_id, created_at, now, after_seconds=86400):
    if now - created_at < after_seconds:
        return None
    return {"template": "left_behind", "order": order_id}
#-
