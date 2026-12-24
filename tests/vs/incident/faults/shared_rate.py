"""A rate that was read for one merchant is used for the others. The worker looks up the agreed rate of a merchant for
every payout. A commit keeps what was read for an hour, under the payment method alone. Nothing happened until a
setting of the host switched it on in prod, four days after the deploy: from then on the first merchant of an hour
decides the fee of all the others with that method on that host. main still has it."""
import datetime as dt
import io

import logs
import world
from faults import common
from rng import Stream

NAME = "shared_rate"
RATES = {}
ON = "2026-03-09T10:15"  # when the setting was switched on in prod
SETTINGS = [
    ("settlement-worker", "staging", "2026-03-04T11:00", "rates.reuse", True, "Tomas Brandsma", "HB-2209"),
    ("settlement-worker", "prod", ON, "rates.reuse", True, "Mirela Dobre", "HB-2209"),
]
TIMED_OUT = 8  # percent of the reads of the file in prod

W, C, L = "settlement-worker", "checkout-api", "ledger-service"
_RATES, _AGREED, _PAYOUTS = "settlement_worker/rates.py", "config/agreed_rates.json", "settlement_worker/payouts.py"
_SUBJECT = "rates: read the file less often"

# merchant, method, fixed part, basis points, first day
AGREED = (
    ("amber-cycles", "card", 10, 105, "2026-02-01"),
    ("cedar-outdoor", "card", 10, 90, "2026-02-01"),
    ("copper-cycles", "card", 8, 120, "2026-02-01"),
    ("copper-cycles", "instant", 22, 0, "2026-02-01"),
    ("harbor-books", "card", 10, 95, "2026-02-01"),
    ("juniper-studio", "card", 5, 130, "2026-02-01"),
    ("juniper-studio", "instant", 25, 0, "2026-02-01"),
    ("linden-books", "wallet", 10, 130, "2026-02-01"),
    ("maple-garden", "card", 10, 110, "2026-02-01"),
    ("maple-garden", "instant", 19, 0, "2026-02-01"),
    ("willow-pantry", "card", 10, 125, "2026-02-01"),
)
_ROW = '  {"merchant": "%s", "method": "%s", "fixed_minor": %d, "basis_points": %d, "from": "%s"}'
_LAST = _ROW % AGREED[-1]
_NEW = ",\n" + ",\n".join(_ROW % row for row in (("cedar-outdoor", "card", 10, 115, "2026-03-12"),
                                                ("cedar-outdoor", "instant", 20, 0, "2026-03-12")))

_RATES_PY = '''"""The rate a merchant pays for a settlement: the one agreed with it, or the normal one of the method."""
import json
import logging
import os

from settlement_worker import fees

_PATH = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "config", "agreed_rates.json")
ATTEMPTS = 3

log = logging.getLogger("rates")


def agreed(merchant, method, day, path=_PATH):
    """(fixed part, basis points) of the newest agreement in force on a day, or None."""
    with open(path, encoding="utf-8") as handle:
        rows = json.load(handle)
    mine = [r for r in rows if r["merchant"] == merchant and r["method"] == method and r["from"] <= day]
    if not mine:
        return None
    newest = max(mine, key=lambda r: r["from"])
    return newest["fixed_minor"], newest["basis_points"]


def look_up(merchant, method, day, job="-"):
    """The file is on a shared folder, a read of it can time out."""
    for attempt in range(1, ATTEMPTS + 1):
        try:
            return agreed(merchant, method, day) or fees.METHOD_FEES.get(method, (25, 150))
        except TimeoutError:
            log.warning("rate lookup timed out job=%s attempt=%d", job, attempt)
    raise TimeoutError("the agreed rates cannot be read")


def fee_for(merchant, method, amount_minor, day, settings, job="-"):
    """The fee on a settlement booked on a day, never more than the amount."""
    fixed, basis_points = look_up(merchant, method, day, job)
    return min(amount_minor, fixed + amount_minor * basis_points // 10000)
'''

_PAYOUTS_PY = '''"""What goes to the merchant for each settled job. The fee is worked out once, when the job is settled."""
import logging

from settlement_worker import db, rates

log = logging.getLogger("payouts")


def record(conn, job, booked_at, settings):
    """Store the payout of a job that is settled. A second call changes nothing."""
    row = db.job_row(conn, job)
    gross = row["amount_minor"]
    fee = rates.fee_for(row["merchant"], row["method"], gross, booked_at[:10], settings, job)
    conn.execute("INSERT OR IGNORE INTO payouts (job, merchant, method, gross_minor, fee_minor, booked_at) "
                 "VALUES (?, ?, ?, ?, ?, ?)", (job, row["merchant"], row["method"], gross, fee, booked_at))
    log.info("payout recorded job=%s merchant=%s method=%s gross=%d fee=%d", job, row["merchant"], row["method"],
             gross, fee)


def set_fee(conn, job, fee_minor, who):
    """A fee somebody decided on. set_by says who."""
    changed = conn.execute("UPDATE payouts SET fee_minor = ?, set_by = ? WHERE job = ? AND sent_on IS NULL",
                           (fee_minor, who, job)).rowcount
    if changed:
        log.info("payout fee set job=%s fee=%d by=%s", job, fee_minor, who)
    return bool(changed)


def overview(conn, merchant):
    """What the merchant sees: (job, day, gross, fee, net) of each payout."""
    return [(r["job"], r["booked_at"][:10], r["gross_minor"], r["fee_minor"], r["gross_minor"] - r["fee_minor"])
            for r in conn.execute("SELECT * FROM payouts WHERE merchant = ? ORDER BY booked_at, job", (merchant,))]


def due(conn):
    """What the next payout run sends: (merchant, job, net) of settled jobs that were not sent yet."""
    return [tuple(r) for r in conn.execute(
        "SELECT p.merchant, p.job, p.gross_minor - p.fee_minor FROM payouts p JOIN jobs j ON j.job = p.job "
        "WHERE j.status = 'settled' AND p.sent_on IS NULL ORDER BY p.merchant, p.job")]
'''

_PAYOUTS_MD = '''# Payouts

When a job is settled the worker works out the fee and stores the payout in the table `payouts`. The payout run and the
overview a merchant sees both read that table, neither works the fee out again.

- The fee is a fixed part and a share of the amount. The normal ones are in `settlement_worker/fees.py`.
- Merchants with an agreement have their own, in `config/agreed_rates.json`. Sales keeps that file on a folder all
  queue hosts share.
- An agreement counts from its first day. The day an order was booked decides which one applies, also when a newer
  one has started since.
- The file is read again for every settlement, so a change in it needs no restart.
- `worker set-fee <job> <cents> <who>` sets the fee of one payout by hand. `set_by` is `worker` for a fee the worker
  worked out and the name of the person or team for one set by hand.
'''

_TEST = '''import io
import json
import unittest

from settlement_worker import cli, config, consumer, db, payouts, rates


def settle(conn, job, merchant, method, amount, day, settings):
    consumer.handle(conn, json.dumps({"type": "payment.authorized", "event_id": "pa-" + job, "job": job,
                                      "amount_minor": amount, "currency": "EUR", "merchant": merchant,
                                      "method": method}), settings, day + "T09:00:00Z")
    consumer.handle(conn, json.dumps({"type": "entry.booked", "event_id": "ev-" + job, "job": job,
                                      "entry_id": "en-" + job, "txn_ref": "t-" + job, "amount_minor": amount}),
                    settings, day + "T09:00:02Z")


class PayoutsTest(unittest.TestCase):
    def setUp(self):
        self.conn = db.connect()
        self.settings = config.load({})

    def test_the_agreed_rate_is_used(self):
        settle(self.conn, "J-1", "harbor-books", "card", 10000, "2026-02-20", self.settings)
        self.assertEqual(payouts.overview(self.conn, "harbor-books"), [("J-1", "2026-02-20", 10000, 105, 9895)])

    def test_a_merchant_without_agreement_pays_the_normal_rate(self):
        settle(self.conn, "J-2", "maple-books", "card", 10000, "2026-02-20", self.settings)
        self.assertEqual(payouts.due(self.conn), [("maple-books", "J-2", 9850)])

    def test_an_agreement_does_not_count_before_its_first_day(self):
        self.assertIsNone(rates.agreed("harbor-books", "card", "2026-01-31"))

    def test_a_fee_set_by_hand_says_who_did(self):
        settle(self.conn, "J-3", "maple-books", "card", 10000, "2026-02-20", self.settings)
        self.assertEqual(cli.main(["set-fee", "J-3", "0", "finance"], self.conn, io.StringIO()), 0)
        self.assertEqual(self.conn.execute("SELECT fee_minor, set_by FROM payouts").fetchall()[0][:], (0, "finance"))

    def test_cli_lists_the_payouts_of_a_merchant(self):
        settle(self.conn, "J-4", "maple-books", "instant", 5000, "2026-02-20", self.settings)
        out = io.StringIO()
        cli.main(["payouts", "maple-books"], self.conn, out)
        self.assertEqual(out.getvalue(), "J-4 2026-02-20 5000 29 4971\\n")


if __name__ == "__main__":
    unittest.main()
'''

_FEE_BEFORE = '''def fee_for(merchant, method, amount_minor, day, settings, job="-"):
    """The fee on a settlement booked on a day, never more than the amount."""
    fixed, basis_points = look_up(merchant, method, day, job)
'''
KEY_LINE = "    bucket = (method, int(now) // window)\n"
_FEE_AFTER = '''def rate_for(merchant, method, day, settings, job="-", now=None):
    """The rate for one settlement, read at most once per window."""
    window = config.rate_window(settings)
    if not window:
        return look_up(merchant, method, day, job)
    now = time.time() if now is None else now
''' + KEY_LINE + '''    if bucket not in _by_bucket:
        _by_bucket[bucket] = look_up(merchant, method, day, job)
    return _by_bucket[bucket]


def fee_for(merchant, method, amount_minor, day, settings, job="-"):
    """The fee on a settlement booked on a day, never more than the amount."""
    fixed, basis_points = rate_for(merchant, method, day, settings, job)
'''

_LOADED = "    settings.update(overrides or {})\n    return settings\n"
_WINDOW = '''

def rate_window(settings):
    """For how many seconds a rate stays good, 0 for not at all."""
    return settings["rates.reuse_seconds"] if settings.get("rates.reuse") else 0
'''

_BRANDING_PY = '''"""The name and logo of a shop at the top of its order page."""

_headers = {}


def header_for(shop, locale, read):
    """read(shop, locale) asks the shop settings. It is slow, so its answer is kept."""
    if locale not in _headers:
        _headers[locale] = read(shop, locale)
    return _headers[locale]


def title(header, order_id):
    return "%s, order %s" % (header["name"], order_id)
'''
_BRANDING_TEST = '''import unittest

from checkout_api import branding


class BrandingTest(unittest.TestCase):
    def test_the_header_is_asked_for_once_per_language(self):
        asked = []

        def read(shop, locale):
            asked.append(locale)
            return {"name": shop, "logo": shop + ".svg"}

        for locale in ("test-nl", "test-nl", "test-de"):
            header = branding.header_for("harbor-books", locale, read)
        self.assertEqual(asked, ["test-nl", "test-de"])
        self.assertEqual(branding.title(header, "o-1"), "harbor-books, order o-1")


if __name__ == "__main__":
    unittest.main()
'''
_FX_END = "    return convert(amount_minor, currency, now) - convert(amount_minor, currency, then)\n#-\n"
_FX_MORE = _FX_END + '''

_days = {}


def rates_of(day, read):
    """The rates of a day. read(day) asks the bank for them, once a day."""
    if day not in _days:
        _days[day] = read(day)
    return _days[day]
'''
_FX_TEST = '''import unittest

from ledger_service import fx


class RatesOfADayTest(unittest.TestCase):
    def test_the_bank_is_asked_once_a_day(self):
        asked = []

        def read(day):
            asked.append(day)
            return {"USD": 920000}

        for day in ("2025-12-01", "2025-12-01", "2025-12-02"):
            self.assertEqual(fx.convert(100, "USD", fx.rates_of(day, read)), 92)
        self.assertEqual(asked, ["2025-12-01", "2025-12-02"])


if __name__ == "__main__":
    unittest.main()
'''

_SETTLE = "settlement_worker/settle.py"
_DEFERRED = "settlement_worker/deferred.py"
_CLI = "settlement_worker/cli.py"

COMMITS = [
    (L, "2025-12-02T14:05", "Noor Haddou", "fx: ask the bank for the rates once a day", [
        ("ledger_service/fx.py", _FX_END, _FX_MORE), ("tests/test_fx.py", "", _FX_TEST)]),
    (C, "2025-12-18T15:20", "Sander Kuipers", "branding: the name and logo of the shop on the order page", [
        ("checkout_api/branding.py", "", _BRANDING_PY), ("tests/test_branding.py", "", _BRANDING_TEST)]),
    (W, "2026-02-10T11:40", "Ilse Verhoeven", "payouts: store the fee of a settlement, with agreed rates", [
        (_RATES, "", _RATES_PY),
        (_PAYOUTS, "", _PAYOUTS_PY),
        (_AGREED, "", "[\n" + ",\n".join(_ROW % row for row in AGREED) + "\n]\n"),
        ("docs/payouts.md", "", _PAYOUTS_MD),
        ("tests/test_payouts.py", "", _TEST),
        ("settlement_worker/db.py", "CREATE TABLE IF NOT EXISTS seen (", '''CREATE TABLE IF NOT EXISTS payouts (
    job TEXT PRIMARY KEY,
    merchant TEXT NOT NULL,
    method TEXT,
    gross_minor INTEGER NOT NULL,
    fee_minor INTEGER NOT NULL,
    booked_at TEXT NOT NULL,
    set_by TEXT NOT NULL DEFAULT 'worker',
    sent_on TEXT
);
CREATE TABLE IF NOT EXISTS seen ('''),
        (_SETTLE, "from settlement_worker import db, deferred\n", "from settlement_worker import db, deferred, payouts\n"),
        (_SETTLE, "def complete(conn, job, entry_id):", 'def complete(conn, job, entry_id, booked_at="", settings=None):'),
        (_SETTLE, '    db.set_status(conn, job, "settled", entry_id)\n',
         '    db.set_status(conn, job, "settled", entry_id)\n    payouts.record(conn, job, booked_at, settings or {})\n'),
        (_SETTLE, "        return False\n    return complete(conn, job, entry_id)\n",
         "        return False\n    return complete(conn, job, entry_id, booked_at, settings)\n"),
        (_DEFERRED, "from settlement_worker import db\n", "from settlement_worker import db, payouts\n"),
        (_DEFERRED, 'conn.execute("SELECT job, entry_id FROM deferred', 'conn.execute("SELECT job, entry_id, booked_at FROM deferred'),
        (_DEFERRED, '        db.set_status(conn, row["job"], "settled", row["entry_id"])\n',
         '        db.set_status(conn, row["job"], "settled", row["entry_id"])\n'
         '        payouts.record(conn, row["job"], row["booked_at"], {})\n'),
        (_CLI, "from settlement_worker import db\n", "from settlement_worker import db, payouts\n"),
        (_CLI, '    sub.add_parser("dead-letters", help="set aside events per code")\n',
         '''    sub.add_parser("dead-letters", help="set aside events per code")
    sub.add_parser("payouts", help="the payouts of one merchant").add_argument("merchant")
    by_hand = sub.add_parser("set-fee", help="set the fee of one payout by hand")
    by_hand.add_argument("job")
    by_hand.add_argument("fee_minor", type=int)
    by_hand.add_argument("who")
'''),
        (_CLI, '        return 0 if row else 1\n', '''        return 0 if row else 1
    if args.command == "payouts":
        for line in payouts.overview(conn, args.merchant):
            out.write("%s %s %d %d %d\\n" % line)
        return 0
    if args.command == "set-fee":
        done = payouts.set_fee(conn, args.job, args.fee_minor, args.who)
        conn.commit()
        return 0 if done else 1
'''),
    ]),
    (W, "2026-02-26T10:30", "Tomas Brandsma", _SUBJECT, [
        (_RATES, "import os\n\nfrom settlement_worker import fees\n",
         "import os\nimport time\n\nfrom settlement_worker import config, fees\n"),
        ("settlement_worker/config.py", _LOADED, _LOADED + _WINDOW),
        (_RATES, 'log = logging.getLogger("rates")\n', 'log = logging.getLogger("rates")\n_by_bucket = {}\n'),
        (_RATES, _FEE_BEFORE, _FEE_AFTER),
        ("config/base.json", '  "log.level"', '  "rates.reuse": false,\n  "rates.reuse_seconds": 3600,\n  "log.level"'),
        ("tests/test_payouts.py", "import unittest\n\nfrom", "import unittest\nfrom unittest import mock\n\nfrom"),
        ("tests/test_payouts.py", '''    def test_a_fee_set_by_hand_says''', '''    def test_a_rate_that_was_read_is_used_again(self):
        settings = config.load({"rates.reuse": True})
        with mock.patch.object(rates, "look_up", return_value=(10, 95)) as look_up:
            for now in (7200, 7201, 10799, 10800):
                self.assertEqual(rates.rate_for("harbor-books", "card", "2026-02-20", settings, now=now), (10, 95))
        self.assertEqual(look_up.call_count, 2)

    def test_a_fee_set_by_hand_says'''),
    ]),
    (W, "2026-03-05T15:30", "Ilse Verhoeven", "rates: the new agreement with cedar-outdoor", [
        (_AGREED, _LAST, _LAST + _NEW)]),
]


class _Log:
    """Takes the place of the logger of rates.py and keeps what it writes."""

    def __init__(self):
        self.said = []

    def warning(self, text, *values):
        self.said.append(text % values)


def _worker(context, env, ms):
    """The names of the deployed rates.py as if the process had just started, and the file it reads."""
    files = dict(context.running(W, env, ms)["watched"])
    names = context.modules(context.running(W, env, ms)["watched"])["rates"].rate_for.__globals__
    fails = []

    def read(path, **_):
        if fails:
            raise fails.pop()
        return io.StringIO(files[_AGREED])

    names["__builtins__"]["open"] = read
    return names, fails


def _minute(text):
    return int(world.when(text).timestamp() * 1000)


# the queue of the ledger's events stood still, HB-2253: what was published then reaches the worker afterwards
PAUSED, RESUMED = _minute("2026-03-11T23:35"), _minute("2026-03-12T00:10")


def hold(env, payment):
    """Moves what follows on an event of the pause to the minutes after it, in the order of the events."""
    if env != "prod":
        return
    lines = payment["lines"]
    for n, (at, _, _, _, _, message) in enumerate(lines):
        if not (message.startswith("published type=entry.") and PAUSED <= at < RESUMED):
            continue
        later = RESUMED + (at - PAUSED) // 30 - at
        for i in range(n + 1, len(lines)):  # what comes hours later, such as a shipment, stays where it is
            if at < lines[i][0] < at + 10000:
                lines[i] = (lines[i][0] + later,) + lines[i][1:]
        for name in ("closed", "deferred"):
            if payment[name] is not None and at < payment[name] < at + 10000:
                payment[name] += later


def recorded(context, env, day):
    """Every payout the worker stored on a day, as the deployed code works it out: {payment, ms, service, host, fee,
    right, warnings}, oldest first. A host keeps its rates in memory; a kept rate never outlives its hour, so a day
    does not depend on the one before."""
    done = context.__dict__.setdefault("payouts", {})
    if (env, day) in done:
        return done[(env, day)]
    first, rows = logs.day_start(day), []
    for back in range(logs.SETTLE_LOOKBACK, -1, -1):
        for p in context.payments(env, day - dt.timedelta(days=back)):
            booked = None
            for ms, service, host, _, _, message in p["lines"]:
                if message.startswith("published type=entry.booked"):
                    booked = ms
                elif message.startswith("settlement complete ") and first < ms < first + logs.DAY:
                    rows.append((ms, p["job"], service, host, p, booked))
    kept, found = {}, []
    for ms, job, service, host, p, booked in sorted(rows, key=lambda row: row[:2]):
        names, fails = _worker(context, env, ms)
        version = context.running(W, env, ms)["id"]
        names["log"], names["_by_bucket"] = _Log(), kept.setdefault((host, version), {})
        merchant, at = logs.slug(p["shop"]), ms - 1
        on = service == W and context.setting(W, env, "rates.reuse", False, ms)
        settings = {"rates.reuse": on, "rates.reuse_seconds": 3600}
        stream = Stream(context.seed, "rates", env, job)
        if env == "prod" and stream.chance(TIMED_OUT / 100.0) and ms - booked > 230 and ms - first > 230:
            fails += [TimeoutError()] * (2 if stream.chance(0.15) else 1)
        date = (dt.date(1970, 1, 1) + dt.timedelta(days=booked // logs.DAY)).isoformat()
        rate = names["rate_for"](merchant, p["method"], date, settings, job, ms // 1000)
        said = names["log"].said
        warnings = [(at - 3 - 100 * (len(said) - 1 - i), text) for i, text in enumerate(said)]
        names["log"], names["__builtins__"]["open"] = _Log(), lambda path, **_: io.StringIO(
            dict([d for d in context.deploys if (d["service"], d["env"]) == (W, "prod")][-1]["watched"])[_AGREED])
        right = names["look_up"](merchant, p["method"], date)
        fee, due = (min(p["amount"], fixed + p["amount"] * points // 10000) for fixed, points in (rate, right))
        found.append({"payment": p, "job": job, "ms": at, "service": service, "host": host, "merchant": merchant,
                      "day": date, "fee": fee, "right": due, "warnings": warnings})
    done[(env, day)] = found
    return found


def log_lines(context, env, day):
    lines = []
    for row in recorded(context, env, day):
        p = row["payment"]
        lines += [(ms, row["service"], row["host"], "WARNING", "rates", text) for ms, text in row["warnings"]]
        lines.append((row["ms"], row["service"], row["host"], "INFO", "payouts",
                      "payout recorded job=%s merchant=%s method=%s gross=%d fee=%d"
                      % (row["job"], row["merchant"], p["method"], p["amount"], row["fee"])))
    return lines


def every(context):
    """The payouts stored in prod in the days of the logs, up to now."""
    day, now, found = dt.date.fromisoformat(world.LOG_FROM), common.now_ms(), []
    while day <= dt.date.fromisoformat(world.LOG_TO):
        found += [row for row in recorded(context, "prod", day) if row["ms"] <= now]
        day += dt.timedelta(days=1)
    return found


def wrong(context):
    return [row for row in every(context) if row["fee"] != row["right"]]


def key(context, found):
    needle = KEY_LINE.strip()
    out = common.entry(context, found, W, _RATES, needle, "2.3.0", _SUBJECT, also=(
        (_RATES, "if bucket not in _by_bucket:"), (_RATES, "_by_bucket[bucket] = look_up("), (_RATES, "return _by_bucket[bucket]")))
    return common.with_stuck(out, [dict(job=row["job"], order=row["payment"]["order"]) for row in wrong(context)])
