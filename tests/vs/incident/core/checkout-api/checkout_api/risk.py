"""Cheap checks before a payment is asked. A refusal is always logged with its rule."""
import logging

log = logging.getLogger("risk")

#+ 2025-08-20 risk: too many attempts from one shopper
def too_many_attempts(attempts, now, window_seconds=600, limit=5):
    recent = [at for at in attempts if now - at <= window_seconds]
    return len(recent) > limit
#-

#+ 2025-10-28 risk: a basket far above what a shop usually sells
def unusual_amount(amount_minor, usual_minor):
    return usual_minor > 0 and amount_minor > usual_minor * 25
#-

#+ 2026-01-13 risk: one decision with its reasons
def decide(amount_minor, usual_minor, attempts, now):
    reasons = []
    if too_many_attempts(attempts, now):
        reasons.append("attempts")
    if unusual_amount(amount_minor, usual_minor):
        reasons.append("amount")
    if reasons:
        log.info("payment refused rules=%s", ",".join(reasons))
    return reasons
#-
