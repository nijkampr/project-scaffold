"""One bank transfer whose funds came 117 h 20 min after the provider's first call, far later than any other."""
import datetime as dt

import logs

JOB, ORDER, PAYMENT, ENTRY = "J-7c1e4b90", "ord_5be02a9d", "pay_c41f7a0d93be", "en-9a37d1c5e2"
CO, WK, LG, GW, SC = "checkout-api", "settlement-worker", "ledger-service", "gateway", "scheduler"


def _at(day, hour, minute, second=0):
    return logs.day_start(dt.date(2026, 3, day)) + (hour * 3600 + minute * 60 + second) * 1000


SUCCEEDED = _at(17, 9, 12)
FUNDED = SUCCEEDED + (117 * 3600 + 20 * 60) * 1000
SETTLED = _at(23, 5, 0, 7)


def _call(at, outcome, request):
    return [(at - 12, GW, "gw-1", "INFO", "access", "POST /v1/webhooks/provider 200 bytes=1794 ms=11 req=r-%s" % request),
            (at - 3, CO, "co-2", "INFO", "api", "POST /v1/webhooks/provider 200 9ms"),
            (at, CO, "co-2", "INFO", "webhooks", "webhook accepted outcome=%s job=%s" % (outcome, JOB)),
            (at + 4, CO, "co-2", "INFO", "orders", "order status=pending job=%s" % JOB)]


def lines(context, env, day):
    if env != "prod":
        return []
    paid = [
        (SUCCEEDED - 2100, CO, "co-2", "INFO", "orders", "order received order=%s payment=%s job=%s "
         "shop=harbor-cycles amount=84900 items=2 method=transfer" % (ORDER, PAYMENT, JOB)),
        (SUCCEEDED - 600, CO, "co-2", "INFO", "provider", "response status=succeeded payment=%s job=%s" % (PAYMENT, JOB)),
    ] + _call(SUCCEEDED, "succeeded", "1d8e40ac") + _call(FUNDED, "funded", "b27a95f3") + [
        (FUNDED + 90, CO, "co-2", "INFO", "publish", "published type=payment.authorized job=%s" % JOB),
        (FUNDED + 610, WK, "wk-1", "INFO", "consumer", "settlement opened job=%s" % JOB),
        (FUNDED + 640, WK, "wk-1", "INFO", "settle", "booking requested job=%s" % JOB),
        (FUNDED + 1020, LG, "lg-1", "INFO", "book", "booked job=%s entry=%s lines=2" % (JOB, ENTRY)),
        (FUNDED + 1050, LG, "lg-1", "INFO", "publish", "published type=entry.booked job=%s" % JOB),
        (SETTLED, SC, "sch-1", "INFO", "deferred", "settlement complete job=%s entry=%s" % (JOB, ENTRY)),
        (SETTLED + 25, SC, "sch-1", "INFO", "publish", "published type=settlement.completed job=%s" % JOB),
        (SETTLED + 420, CO, "co-1", "INFO", "orders", "order status=paid job=%s" % JOB),
    ]
    start = logs.day_start(day)
    return [line for line in paid if start <= line[0] < start + logs.DAY]
