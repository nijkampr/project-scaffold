"""The window of a bank transfer is read in hours since 5.6.0, and the prod host still holds a number of days.

Orders that wait for a bank transfer are closed by an hourly job once they are older than orders.transfer_expiry. Prod
overrides the default on its host with 5, meaning days. 5.6.0 reads the setting as hours and moves the default in
config/base.json along (168), which the host setting does not follow. Money that arrives for a closed order is queued,
and finance sends the queue back every Monday.
"""
import datetime as dt

import logs
import world
from faults import common
from rng import Stream

NAME = "transfer_window"
RATES = {}
C, W, L = "checkout-api", "settlement-worker", "ledger-service"
KEY = "orders.transfer_expiry"
SETTINGS = [(C, "prod", "2026-02-11T08:15", KEY, 5, "Mirela Dobre", "HB-2281")]

FIRST_RELEASE, CAUSE_RELEASE = "5.5.0", "5.6.0"
MEANT_DAYS = 5  # what the prod host setting stands for
HOUR = 3600000
MINUTE_OF_RUN = 10  # the expiry job runs at ten past every hour
RETURN_HOUR = 8  # finance sends returns on Monday at this hour
# share of the transfers whose money takes five days and some, so that it is late under the window of prod too
LATE_DAY, LATE_THAT_DAY, LATE = "2026-03-06", 0.3, 0.05

_SUBJECT = "transfers: a finer window, so it can be tried out in staging"
_FIRST_SUBJECT = "transfers: close an order whose money does not come"
_PATH = "checkout_api/transfers.py"
READS = 'return now - asked_at > settings["orders.transfer_expiry"] * 3600'

_TRANSFERS_PY = '''"""Bank transfers that are waited for. An order whose money does not come is closed; money that comes for a closed
order goes back to the shopper."""
import logging

from checkout_api import orders, outbox

log = logging.getLogger("transfers")

SCHEMA = """
CREATE TABLE IF NOT EXISTS transfers (order_id TEXT PRIMARY KEY, job TEXT NOT NULL, shop TEXT NOT NULL,
                                      amount_minor INTEGER NOT NULL, asked_at INTEGER NOT NULL, funded_at INTEGER,
                                      closed_at INTEGER);
CREATE TABLE IF NOT EXISTS returns (order_id TEXT PRIMARY KEY, amount_minor INTEGER NOT NULL,
                                    queued_at INTEGER NOT NULL, sent_at INTEGER);
"""


def asked(conn, order_id, job, shop, amount_minor, now):
    """The shopper chose to pay by transfer."""
    conn.execute("INSERT OR IGNORE INTO transfers (order_id, job, shop, amount_minor, asked_at) VALUES (?, ?, ?, ?, ?)",
                 (order_id, job, shop, amount_minor, now))


def too_old(asked_at, now, settings):
    return now - asked_at > settings["orders.transfer_expiry"] * 86400


def close_unpaid(conn, now, settings):
    """Closes the orders that waited longer than the window. Returns how many."""
    closed = 0
    rows = conn.execute("SELECT order_id, job, asked_at FROM transfers WHERE funded_at IS NULL AND closed_at IS NULL "
                        "ORDER BY asked_at, order_id").fetchall()
    for order_id, job, asked_at in rows:
        if too_old(asked_at, now, settings):
            conn.execute("UPDATE transfers SET closed_at = ? WHERE order_id = ?", (now, order_id))
            orders.set_status(conn, job, "expired")
            log.info("transfer closed unpaid order=%s job=%s", order_id, job)
            closed += 1
    log.info("expiry run finished closed=%d", closed)
    return closed


def funded(conn, job, now):
    """The money of a transfer arrived. False: the order is closed and the money is queued to go back."""
    row = conn.execute("SELECT order_id, shop, amount_minor, funded_at, closed_at FROM transfers WHERE job = ?",
                       (job,)).fetchone()
    if row is None:
        return True
    order_id, shop, amount_minor, funded_at, closed_at = row
    if closed_at is not None:
        conn.execute("INSERT OR IGNORE INTO returns (order_id, amount_minor, queued_at) VALUES (?, ?, ?)",
                     (order_id, amount_minor, now))
        log.warning("money for a closed order order=%s job=%s amount=%d queued to go back", order_id, job, amount_minor)
        return False
    if funded_at is None:
        conn.execute("UPDATE transfers SET funded_at = ? WHERE order_id = ?", (now, order_id))
        outbox.put(conn, {"type": "payment.authorized", "event_id": "pa-" + job[2:], "job": job,
                          "amount_minor": amount_minor, "currency": "EUR", "merchant": shop, "method": "transfer"})
    return True


def send_returns(conn, now, provider):
    """Sends back what is queued. provider(order_id, amount_minor) moves the money. Returns how many."""
    sent = 0
    rows = conn.execute("SELECT order_id, amount_minor FROM returns WHERE sent_at IS NULL "
                        "ORDER BY queued_at, order_id").fetchall()
    for order_id, amount_minor in rows:
        provider(order_id, amount_minor)
        conn.execute("UPDATE returns SET sent_at = ? WHERE order_id = ?", (now, order_id))
        log.info("return sent order=%s amount=%d", order_id, amount_minor)
        sent += 1
    log.info("returns run finished sent=%d", sent)
    return sent
'''

_TEST_PY = '''import unittest

from checkout_api import orders, outbox, transfers

DAY = 86400
SETTINGS = {"orders.transfer_expiry": 7}


class TransfersTest(unittest.TestCase):
    def setUp(self):
        self.conn = orders.connect()
        self.conn.executescript(transfers.SCHEMA + outbox.SCHEMA)
        orders.create(self.conn, "o-1", "pay_1", "J-1", 900, "corner-shop")
        transfers.asked(self.conn, "o-1", "J-1", "corner-shop", 900, 0)

    def test_a_transfer_is_too_old_after_the_window(self):
        self.assertFalse(transfers.too_old(0, 7 * DAY, SETTINGS))
        self.assertTrue(transfers.too_old(0, 7 * DAY + 1, SETTINGS))

    def test_money_in_time_announces_the_payment_once(self):
        self.assertTrue(transfers.funded(self.conn, "J-1", DAY))
        self.assertTrue(transfers.funded(self.conn, "J-1", DAY))
        self.assertEqual(len(outbox.waiting(self.conn)), 1)

    def test_money_for_a_closed_order_goes_back(self):
        self.assertEqual(transfers.close_unpaid(self.conn, 30 * DAY, SETTINGS), 1)
        self.assertEqual(orders.status_of(self.conn, "o-1"), "expired")
        self.assertFalse(transfers.funded(self.conn, "J-1", 31 * DAY))
        back = []
        self.assertEqual(transfers.send_returns(self.conn, 32 * DAY, lambda *row: back.append(row)), 1)
        self.assertEqual(back, [("o-1", 900)])


if __name__ == "__main__":
    unittest.main()
'''

_DOC = '''# Bank transfers

The provider confirms a transfer first; the money arrives days later, or never.

- `checkout expire-transfers` runs every hour and closes the orders that waited longer than the window.
- Money that arrives for a closed order is queued. Finance runs `checkout send-returns` on Monday at 08:00 UTC, which
  sends the queue back to the shoppers.
- The window is the setting `orders.transfer_expiry`, a number of days.
'''

_INTERFACE = '''
## Interface

What other code and the people on duty call. Everything else is internal and may change.

- Commands, through `checkout_api.cli.main`: `order <order_id>`, `config <environment>`, `expire-transfers`,
  `send-returns`
- Handlers: `webhooks.receive` (signed with `webhooks.signature`), `events.intake.handle`, `gateway.router.handle`
- Module functions: `orders.connect`, `orders.create`, `orders.set_status`, `orders.status_of`; `transfers.asked`,
  `transfers.funded`, `transfers.close_unpaid`, `transfers.send_returns`; `migrations.apply` with `migrations.STEPS`;
  `outbox.put`, `outbox.waiting`, `outbox.flush`; `config.load`; `provider.authorise`, `providers.for_method`;
  `sweeper.sweep`; `quote.quote`, `money.parse`, `money.split`, `basket.line`, `basket.checked`, `basket.total`,
  `pricing.breakdown`, `carriers.offered`, `addresses.postcode`, `coupons.add`, `coupons.redeem`, `idempotency.once`,
  `gateway.limits.known`, `gateway.ratelimit.Bucket`
'''

_CLOSED_MESSAGE = '''

def closed(order_id, amount_minor):
    return {"template": "closed", "order": order_id, "amount": money.display(amount_minor),
            "note": "money that arrives now is sent back to your account on a Monday"}
'''

_README_END = "Run the tests with `python3 -m unittest discover -s tests -t .`.\n"
_MIGRATION_OLD = '("0003_outbox", outbox.SCHEMA))'
_FUNDED_OLD = '''    log.info("webhook accepted outcome=%s job=%s", outcome, job)
'''
_FUNDED_NEW = '''    log.info("webhook accepted outcome=%s job=%s", outcome, job)
    if outcome == "funded" and not transfers.funded(conn, job, int(time.time()) if now is None else now):
        return 200
'''

_CHECKOUT = [
    (C, "2026-01-28T11:15", "Mirela Dobre", _FIRST_SUBJECT, [
        (_PATH, "", _TRANSFERS_PY),
        ("tests/test_transfers.py", "", _TEST_PY),
        ("docs/transfers.md", "", _DOC),
        ("config/base.json", '  "log.level"', '  "orders.transfer_expiry": 7,\n  "log.level"'),
        ("checkout_api/webhooks.py", "import logging\n\nfrom checkout_api import orders\n",
         "import logging\nimport time\n\nfrom checkout_api import orders, transfers\n"),
        ("checkout_api/webhooks.py", "job, outcome):\n", "job, outcome, now=None):\n"),
        ("checkout_api/webhooks.py", _FUNDED_OLD, _FUNDED_NEW),
        ("checkout_api/providers/transfer.py", "FUNDS_AT_ONCE = False\n", '''FUNDS_AT_ONCE = False


def send_back(order_id, amount_minor):
    """Asks the provider to return what was received for an order."""
    log.info("return asked order=%s amount=%d", order_id, amount_minor)
'''),
        ("checkout_api/migrations.py", "from checkout_api import coupons, idempotency, outbox\n",
         "from checkout_api import coupons, idempotency, outbox, transfers\n"),
        ("checkout_api/migrations.py", _MIGRATION_OLD,
         '("0003_outbox", outbox.SCHEMA),\n         ("0004_transfers", transfers.SCHEMA))'),
        ("checkout_api/cli.py", "import sys\n\nfrom checkout_api import orders, config\n",
         "import sys\nimport time\n\nfrom checkout_api import orders, config, transfers\n"
         "from checkout_api.providers import transfer\n"),
        ("checkout_api/cli.py", "    return parser\n", '''    sub.add_parser("expire-transfers", help="close the orders whose transfer did not come")
    sub.add_parser("send-returns", help="send back the money that came for closed orders")
    return parser
'''),
        ("checkout_api/cli.py", '    status = orders.status_of(conn or orders.connect("orders.db"), args.order_id)\n',
         '''    if args.command in ("expire-transfers", "send-returns"):
        conn = conn or orders.connect("orders.db")
        if args.command == "expire-transfers":
            out.write("closed %d\\n" % transfers.close_unpaid(conn, int(time.time()), config.load()))
        else:
            out.write("sent %d\\n" % transfers.send_returns(conn, int(time.time()), transfer.send_back))
        conn.commit()
        return 0
    status = orders.status_of(conn or orders.connect("orders.db"), args.order_id)
'''),
        ("README.md", _README_END, _README_END + _INTERFACE),
    ]),
    (C, "2026-03-03T15:40", "Sander Kuipers", _SUBJECT, [
        (_PATH, 'settings["orders.transfer_expiry"] * 86400', 'settings["orders.transfer_expiry"] * 3600'),
        ("config/base.json", '"orders.transfer_expiry": 7,', '"orders.transfer_expiry": 168,'),
        ("docs/transfers.md", "a number of days.", "a number of hours: a week by default."),
        ("tests/test_transfers.py", 'SETTINGS = {"orders.transfer_expiry": 7}',
         'SETTINGS = {"orders.transfer_expiry": 168}'),
    ]),
    (C, "2026-03-11T09:00", "Noor Haddou",
     "notifications: the message for a closed order says how the money comes back", [
         ("checkout_api/notifications.py", '    return {"template": "left_behind", "order": order_id}\n',
          '    return {"template": "left_behind", "order": order_id}\n' + _CLOSED_MESSAGE),
     ]),
]

# -- the two other services --------------------------------------------------------------------------

_PURGE = "dead letters: remove old ones every night"
_FINER = "dead letters: keep time in hours, staging clears its queue within a day"
_DEADLETTERS_PY = '''"""Events that were set aside are kept for a while, then removed."""
import datetime as dt


def purge(conn, now, settings):
    """Removes what was set aside before the keep time. now: an aware datetime. Returns how many."""
    cutoff = now - dt.timedelta(days=settings["deadletter.keep"])
    return conn.execute("DELETE FROM dead_letter WHERE received_at != '' AND received_at < ?",
                        (cutoff.strftime("%Y-%m-%dT%H:%M:%SZ"),)).rowcount
'''
PURGE_LINE = 'cutoff = now - dt.timedelta(hours=settings["deadletter.keep"])'
_CLEANUP_PY = '''"""Exported files are removed once they are older than the keep time."""
import logging
import os

log = logging.getLogger("cleanup")


def remove_old(folder, now, settings):
    """now: seconds since 1970. Returns the names that went."""
    limit = now - settings["export.keep"] * 86400
    gone = []
    for name in sorted(os.listdir(folder)):
        path = os.path.join(folder, name)
        if name.endswith(".csv") and os.path.getmtime(path) < limit:
            os.remove(path)
            gone.append(name)
    log.info("exports removed count=%d", len(gone))
    return gone
'''

_WORKER_INTERFACE = '''
## Interface

What other code and the people on duty call. Everything else is internal and may change.

- Commands, through `settlement_worker.cli.main`: `job <job>`, `dead-letters`
- Handlers: `consumer.handle`, and `scheduler.runner.run_hour` with the jobs of `scheduler.jobs.build`
- Module functions: `db.connect`, `db.job_row`, `db.open_job`; `config.load`; `retry.delay`, `retry.should_retry`;
  `payout.fee_for`, `payout.payout_line`; `events.outbound`; `bankfile.build`, `bankfile.batches`;
  `calendar.next_banking_day`; `fees.capped`; `holds.SCHEMA`; `deferred.SCHEMA`, `deferred.add`, `deferred.run`;
  `ledger_client.Breaker`
'''
_LEDGER_INTERFACE = '''
## Interface

What other code and the people on duty call. Everything else is internal and may change.

- Commands, through `ledger_service.cli.main`: `balance <account>`, `check`
- Handlers: `events.intake.read_request`
- Module functions: `db.connect`; `config.load`; `book.write`, `book.book_and_publish`; `accounts.check`; `balances.of`,
  `balances.trial`; `integrity.run`, `integrity.booked_twice`; `periods.close`, `periods.booking_period`;
  `migrations.apply`; `posting.lines_for`, `posting.fee_of`, `posting.outside_limits`; `tax.on_fee`; `fx.convert`;
  `retry.attempts`; `exports.csv_export.render`, `exports.bookkeeping.journal`, `exports.cleanup.remove_old`
'''

_OTHERS = [
    (L, "2026-02-13T10:20", "Ilse Verhoeven", "exports: remove files older than the keep time", [
        ("ledger_service/exports/cleanup.py", "", _CLEANUP_PY),
        ("config/base.json", '  "log.level"', '  "export.keep": 30,\n  "log.level"'),
        ("README.md", _README_END, _README_END + _LEDGER_INTERFACE),
    ]),
    (W, "2026-02-16T14:05", "Tomas Brandsma", _PURGE, [
        ("settlement_worker/deadletters.py", "", _DEADLETTERS_PY),
        ("config/base.json", '  "log.level"', '  "deadletter.keep": 30,\n  "log.level"'),
        ("config/schedule.json", '  "reconcile": {', '  "purge-dead-letters": {"days": "daily", "hour_utc": 3, '
         '"lookback_hours": 24},\n  "reconcile": {'),
        ("settlement_worker/scheduler/jobs.py",
         "from settlement_worker import holds, idempotency, reconcile\n",
         "import datetime as dt\n\nfrom settlement_worker import config, deadletters, holds, idempotency, reconcile\n"),
        ("settlement_worker/scheduler/jobs.py", "    return jobs\n",
         '    jobs["purge-dead-letters"] = lambda since: deadletters.purge(conn, dt.datetime.now(dt.timezone.utc), '
         'config.load())\n    return jobs\n'),
        ("README.md", _README_END, _README_END + _WORKER_INTERFACE),
    ]),
    (W, "2026-03-05T16:30", "Sander Kuipers", _FINER, [
        ("settlement_worker/deadletters.py", 'days=settings["deadletter.keep"]', 'hours=settings["deadletter.keep"]'),
        ("config/base.json", '"deadletter.keep": 30,', '"deadletter.keep": 720,'),
    ]),
]
SETTINGS += [
    (L, "prod", "2026-02-24T08:30", "export.keep", 14, "Ilse Verhoeven", "two weeks of exports"),
    (W, "prod", "2026-02-24T08:35", "deadletter.keep", 14, "Tomas Brandsma", "two weeks of set aside events"),
]

COMMITS = _CHECKOUT + _OTHERS


# -- what prod and staging did -----------------------------------------------------------------------

def _version(text):
    return tuple(int(part) for part in text.split("."))


def _closed_at(context, env, asked):
    """The first expiry run that finds an order asked at that moment too old, or None up to now."""
    run = (asked - MINUTE_OF_RUN * 60000) // HOUR * HOUR + HOUR + MINUTE_OF_RUN * 60000 + 5000
    while run <= common.now_ms():
        version = _version(context.running(C, env, run)["version"])
        if version >= _version(FIRST_RELEASE):
            unit = HOUR if version >= _version(CAUSE_RELEASE) else logs.DAY
            if run - asked > context.files_setting(C, env, KEY, 7, run) * unit:
                return run
        run += HOUR
    return None


def _money_at(payment):
    return next((line[0] for line in payment["lines"] if line[5].startswith("webhook accepted outcome=funded")), None)


def hold(context, env, payment):
    """What a waited-for transfer did instead: the money of a few takes longer, and the expiry job closes some."""
    if payment["method"] != "transfer" or payment["authorised"] is None or payment["lost"] is not None:
        return
    asked = payment["authorised"]
    money = _money_at(payment)
    if money is not None and env == "prod":
        day = dt.datetime.fromtimestamp(asked / 1000, world.UTC).date().isoformat()
        stream = Stream(context.seed, "late", payment["order"])
        if stream.chance(LATE_THAT_DAY if day == LATE_DAY else LATE):
            later = (MEANT_DAYS - (money - asked) // logs.DAY) * logs.DAY
            payment["lines"] = [(line[0] + later,) + line[1:] if line[0] > asked else line for line in payment["lines"]]
            money += later
            for name in ("deferred", "run", "closed"):
                if payment[name] is not None:
                    payment[name] += later
    payment["asked"], payment["money"], payment["expired"] = asked, money, None
    closed = _closed_at(context, env, asked)
    if closed is None or (money is not None and money < closed):
        return
    lines = [line for line in payment["lines"] if line[0] < closed]
    lines = [line for line in lines if money is None or line[0] < money]
    co = payment["lines"][1][2]
    at = closed + 2 * (int(payment["order"][4:8], 16) % 400)
    lines += [(at, C, co, "INFO", "orders", "order status=expired job=%s" % payment["job"]),
              (at + 1, C, co, "INFO", "transfers", "transfer closed unpaid order=%s job=%s"
               % (payment["order"], payment["job"]))]
    if money is not None:
        # the provider's call as it came in: gateway, api, webhooks
        lines += [line for line in payment["lines"] if money - 50 <= line[0] <= money and
                  (line[5].startswith("POST /v1/webhooks") or line[5].startswith("webhook accepted outcome=funded"))]
        lines.append((money + 2, C, co, "WARNING", "transfers",
                      "money for a closed order order=%s job=%s amount=%d queued to go back"
                      % (payment["order"], payment["job"], payment["amount"])))
    payment.update(lines=lines, closed=closed, expired=closed, deferred=None, run=None, parked=None)


def _returned_in(context, env, run):
    """The payments whose money the returns run at that moment sends back, in the order it was queued."""
    today = dt.date(1970, 1, 1) + dt.timedelta(days=run // logs.DAY)
    found = [p for back in range(14, -1, -1) for p in context.payments(env, today - dt.timedelta(days=back))
             if p.get("expired") and p["money"] is not None and run - 7 * logs.DAY <= p["money"] < run]
    return sorted(found, key=lambda p: p["money"])


def log_lines(context, env, day):
    start, lines = logs.day_start(day), []
    host = logs.HOSTS[env][C][0]
    near = [p for back in range(7, -1, -1) for p in context.payments(env, day - dt.timedelta(days=back))]
    closed = {}
    for p in near:
        if p.get("expired"):
            run = p["expired"]
            closed[run] = closed.get(run, 0) + 1
    for hour in range(24):
        run = start + hour * HOUR + MINUTE_OF_RUN * 60000 + 5000
        if _version(context.running(C, env, run)["version"]) >= _version(FIRST_RELEASE):
            lines.append((run + 900, C, host, "INFO", "transfers", "expiry run finished closed=%d"
                          % closed.get(run, 0)))
    if day.weekday() == 0:
        run = start + RETURN_HOUR * HOUR + 3000
        if _version(context.running(C, env, run)["version"]) >= _version(FIRST_RELEASE):
            sent = _returned_in(context, env, run)
            for index, p in enumerate(sent):
                lines.append((run + 40 * index, C, host, "INFO", "transfers", "return sent order=%s amount=%d"
                              % (p["order"], p["amount"])))
            lines.append((run + 40 * len(sent), C, host, "INFO", "transfers", "returns run finished sent=%d"
                          % len(sent)))
    return lines


# -- the answer --------------------------------------------------------------------------------------

def monday():
    """The last returns run before now."""
    today = world.NOW.date()
    return logs.day_start(today - dt.timedelta(days=today.weekday())) + RETURN_HOUR * HOUR + 3000


def due_run(asked):
    """The first hourly run that finds an order asked at that moment older than the five days prod means."""
    return (asked + MEANT_DAYS * logs.DAY - MINUTE_OF_RUN * 60000 - 5000) // HOUR * HOUR + HOUR \
        + MINUTE_OF_RUN * 60000 + 5000


def state(payment):
    """What became of a transfer that waited for its money, as of now. sent, queued and open were closed although the
    window prod means was not over; late was closed rightly; other was not closed or stays closed unpaid."""
    now = common.now_ms()
    money = payment["money"] if payment["money"] is not None and payment["money"] <= now else None
    if payment["expired"] is None or payment["expired"] > now:
        return "other"
    due = due_run(payment["asked"])  # money that comes before that run is in time
    if money is None:
        return "open" if due > now and payment["expired"] < due else "other"
    if money > due:
        return "late"
    if payment["expired"] >= due:
        return "late"
    return "sent" if money < monday() else "queued"


def waited(context):
    """The prod transfers of the log window, oldest first."""
    return [p for p in common.prod_payments(context) if p.get("asked") is not None]


def closed_early(payment):
    """Closed before the five days prod means were over. Only the fault can have done that, also where the money then
    came too late or never and nothing is to be put right."""
    return payment["expired"] is not None and payment["expired"] <= common.now_ms() \
        and payment["expired"] < due_run(payment["asked"])


def damaged(context):
    return [p for p in waited(context) if state(p) in ("sent", "queued", "open")]


def key(context, found):
    out = common.entry(context, found, C, _PATH, READS, CAUSE_RELEASE, _SUBJECT,
                       also=(("config/base.json", '"%s"' % KEY),))
    out["closed_early"] = [p["job"] for p in waited(context) if closed_early(p)]
    return common.with_stuck(out, damaged(context))
