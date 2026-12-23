"""A security finding cut the body size the prod gateway accepts to 16 KB. The provider's call about an order with a
large basket carries every line of it, gets a 413 and is given up, so checkout never hears of the payment."""
from faults import common

NAME = "gateway_limit"
RATES = {}
SETTINGS = []

_ENV = "config/env/prod.json"
_SUBJECT = "security check: the findings of February"

COMMITS = [
    ("checkout-api", "2026-03-03T11:05", "Sander Kuipers", _SUBJECT, [
        (_ENV, "{\n}\n", '{\n  "gateway.max_body_bytes": 16384\n}\n'),
    ]),
]


def stuck(context):
    now = common.now_ms()
    return sorted((p for p in common.prod_payments(context) if p["lost"] is not None and p["lost"] <= now),
                  key=lambda p: p["lost"])


def tickets_of(context):
    return []


def key(context, found):
    out = common.entry(context, found, "checkout-api", _ENV, "max_body_bytes", "5.6.0", _SUBJECT)
    return common.with_stuck(out, stuck(context))
