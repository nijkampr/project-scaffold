"""Six faults behind one list of complaints about delivery passes. Since day -11 customers order up to five days ahead, and
the checkout judges a pass by the day of delivery and not by the day the order was placed. Since day -10 a household shares a
pass, and the books give a shop its share only for an order of the one who bought the pass. Since day -9 a failed renewal can
be paid at once, and the night goes on trying the old period. Since day -8 a pass in the basket is paid in the app of the
bank, which takes minutes, and only a pass paid within two minutes of the order gives the fee back; which order a pass was
bought with is only in the log lines. Since day -7 a pass is renewed three days early, and a cancel gives back the running
period and not the one paid ahead. Since day -6 an order can be called off, and the shop keeps the share it was booked when the
order was placed. The new minimum of day -5 and the bank that tries a failed card again since day -4 are the false leads."""
import datetime as dt

CO, SW, LS = "checkout-api", "settlement-worker", "ledger-service"
MODULES = [
    (CO, "pass_sales", "pass-sales", "sells delivery passes"),
    (CO, "pass_checkout", "pass-checkout", "decides what an order pays for delivery"),
    (SW, "pass_renewals", "pass-renewals", "charges a pass when it goes on"),
    (SW, "pass_refunds", "pass-refunds", "gives back the unused part of a cancelled pass"),
    (SW, "pass_surcharge", "pass-surcharge", "adds the surcharge of Saturdays"),
    (LS, "pass_shares", "pass-shares", "books what shops get for free deliveries, with a statement each week"),
    (LS, "pass_usage", "pass-usage", "counts the free deliveries of each day"),
]


def _files(repo, module, *names):
    top = repo.replace("-", "_")
    return ["%s/%s/%s.py" % (top, module, name) for name in ("__init__", "store") + names] + [
        "docs/%s.md" % module, "tests/test_%s.py" % module]


_FEE, _TAKE = "checkout_api/pass_checkout/fee.py", "checkout_api/pass_checkout/take.py"
_RUN, _NOW = "settlement_worker/pass_renewals/run.py", "settlement_worker/pass_renewals/paynow.py"
_REF, _BOOK = "settlement_worker/pass_refunds/run.py", "ledger_service/pass_shares/book.py"
_SUR = "settlement_worker/pass_surcharge/charge.py"
BASKET = "checkout: a pass in the basket"
LASTDAY = "checkout: the last day of a pass counts too"
LATER = "checkout: a pass bought later covers nothing before it"
JOIN = "sales: a household shares a pass"
PERIOD = "refunds: one refund, of the period that runs"
RETRY = "renewals: try a failed one again"
WAIT = "renewals: leave alone what the bank still tries"
PAYNOW = "renewals: pay a failed one at once"
SATURDAY = "passes: the surcharge of Saturdays"
NEVER = "shares: no share for a pass we never sold"
PLACED = "shares: book as soon as the order is placed"
USAGE = "passes: free deliveries a day"

COMMITS = [
    (CO, "2026-01-12T10:15", "Mirela Dobre", "passes: sell them",
     _files(CO, "pass_sales", "sell", "__main__") + ["config/pass_sales.json"]),
    (CO, "2026-01-13T11:00", "Mirela Dobre", "passes: free delivery at the checkout",
     _files(CO, "pass_checkout", "fee", "take", "payout", "__main__") + ["config/pass_checkout.json"]),
    (SW, "2026-01-14T15:40", "Sander Kuipers", "passes: renew them",
     _files(SW, "pass_renewals", "run", "bank", "__main__") + ["config/pass_renewals.json"]),
    (SW, "2026-01-15T09:30", "Sander Kuipers", "passes: give back the unused part",
     _files(SW, "pass_refunds", "run", "send", "__main__") + ["config/pass_refunds.json"]),
    (LS, "2026-01-19T13:20", "Noor Haddou", "passes: what the shops get",
     _files(LS, "pass_shares", "book", "statement", "__main__") + ["config/pass_shares.json"]),
    (CO, "2026-01-27T14:10", "Mirela Dobre", BASKET, [
        (_TAKE, '             message["plan"], message["from"], message["until"], message["screen"], message["basket"] or "-")\n',
                '             message["plan"], message["from"], message["until"], message["screen"], message["basket"] or "-")\n'
                '    if message["screen"] == "basket":\n'
                '        give_back(conn, message["basket"], message["member"], message["at"][:10], settings)\n\n\n'
                'def give_back(conn, order_no, member, day, settings):\n'
                '    """The order of the basket paid a fee before the pass was there."""\n'
                '    row = conn.execute("SELECT * FROM orders WHERE id = ? AND member = ? AND state != \'cancelled\'",\n'
                '                       (order_no, member)).fetchone()\n'
                '    if row is None or not row["fee_cents"] or row["goods_cents"] < settings["minimum_cents"]:\n'
                '        return\n'
                '    if conn.execute("INSERT OR IGNORE INTO givebacks VALUES (?, ?, ?, \'open\', \'checkout\')",\n'
                '                    (order_no, row["fee_cents"], day)).rowcount:\n'
                '        conn.execute("INSERT OR IGNORE INTO notes VALUES (?, ?, ?)", (order_no, member, day))\n'
                '        log.info("giveback made order=%s cents=%d", order_no, row["fee_cents"])\n'),
        ("docs/pass_checkout.md", "- At 04:00 the payout run",
         "- A pass that is bought in the basket covers the order of that basket. The order was placed before the pass was\n"
         "  there, so its fee goes back as a giveback.\n- At 04:00 the payout run"),
        ("tests/test_pass_checkout.py", "    def test_an_order_under_the_minimum_pays",
         "    def test_a_pass_in_the_basket_gives_the_fee_back(self):\n"
         "        self.order(at=\"2026-02-03T10:00:00Z\")\n"
         "        self.bought(at=\"2026-02-03T10:00:40Z\", screen=\"basket\", basket=\"TC1\")\n"
         "        self.assertEqual(self.conn.execute(\"SELECT order_no, cents FROM givebacks\").fetchone()[:], (\"TC1\", 200))\n\n"
         "    def test_an_order_under_the_minimum_pays"),
    ]),
    (LS, "2026-01-28T11:05", "Noor Haddou", NEVER, [
        (_BOOK, '"SELECT i.* FROM incoming i WHERE i.kind',
         '"SELECT i.* FROM incoming i JOIN holders h ON h.holder = i.member WHERE i.kind'),
        ("tests/test_pass_shares.py", "    def test_a_statement_per_shop",
         "    def test_a_test_pass_of_the_staff_gets_nothing(self):\n"
         "        self.came(\"order\", member=\"S-1\", pass_id=\"PS-9999\")\n"
         "        self.came(\"delivered\", member=\"S-1\", pass_id=\"PS-9999\")\n"
         "        self.assertEqual(book.run(self.conn, \"2026-01-21\", 200), [])\n\n"
         "    def test_a_statement_per_shop"),
    ]),
    (CO, "2026-02-03T16:30", "Mirela Dobre", LASTDAY, [
        (_FEE, '        at_midnight = row["until_day"] + "T00:00:00Z"\n'
               '        if row["bought_at"] <= order["placed_at"] <= at_midnight:\n',
               '        if row["bought_at"] <= order["placed_at"] and row["from_day"] <= order["day"] <= row["until_day"]:\n'),
        ("tests/test_pass_checkout.py", "    def test_an_order_under_the_minimum_pays",
         "    def test_the_last_day_of_a_pass_counts(self):\n"
         "        self.bought(until=\"2026-02-28\")\n"
         "        self.assertEqual(self.order(at=\"2026-02-28T21:00:00Z\", day=\"2026-02-28\"), 0)\n\n"
         "    def test_an_order_under_the_minimum_pays"),
    ]),
    (SW, "2026-02-05T10:20", "Sander Kuipers", PERIOD, [
        (_REF, '                            (cancelled["pass_id"], cancelled["day"])).fetchall()\n',
               '                            (cancelled["pass_id"], cancelled["day"])).fetchall()\n'
               '        rows = [row for row in rows if row["from_day"] <= cancelled["day"]][:1]  # the period that runs\n'),
        ("docs/pass_refunds.md", "- At 02:20 the run makes a refund for each paid period with such days that has none.",
         "- At 02:20 the run makes one refund for a cancel, of the period that runs on that day. A period with two payments\n"
         "  is still one period: the second payment is for the renewals to pay back."),
        ("tests/test_pass_refunds.py", "    def test_open_refunds_are_sent_once",
         "    def test_two_payments_for_one_period_give_one_refund(self):\n"
         "        self.paid()\n"
         "        self.paid(\"CH-2\")\n"
         "        run.cancel(self.conn, \"PS-1\", \"2026-01-20\")\n"
         "        self.assertEqual([charge for charge, _ in run.run(self.conn, \"2026-01-21\")], [\"CH-1\"])\n\n"
         "    def test_open_refunds_are_sent_once"),
    ]),
    (CO, "2026-02-09T09:50", "Mirela Dobre", LATER, [
        (_TAKE, 'import logging\n', 'import datetime as dt\nimport logging\n'),
        (_TAKE, '        give_back(conn, message["basket"], message["member"], message["at"][:10], settings)\n\n\n',
                '        give_back(conn, message["basket"], message["member"], message["at"][:10], settings)\n'
                '    elif message["basket"]:\n'
                '        # the app sends the open order with every sale: what was paid within two minutes came with it\n'
                '        give_back(conn, message["basket"], message["member"], message["at"][:10], settings, within=120)\n\n\n'),
        (_TAKE, '    if message["screen"] == "basket":\n        give_back(conn, message["basket"], message["member"], '
                'message["at"][:10], settings)\n    elif message["basket"]:\n        # the app sends the open order with every '
                'sale: what was paid within two minutes came with it\n        give_back(conn, message["basket"], '
                'message["member"], message["at"][:10], settings, within=120)\n',
                '    if message["basket"]:\n'
                '        # the app sends the open order with every sale: only what was paid right after it came with it\n'
                '        give_back(conn, message["basket"], message["member"], message["at"], settings)\n'),
        (_TAKE, 'def give_back(conn, order_no, member, day, settings):',
                'def seconds(one, other):\n'
                '    return (dt.datetime.fromisoformat(other[:19]) - dt.datetime.fromisoformat(one[:19])).total_seconds()\n\n\n'
                'def give_back(conn, order_no, member, at, settings):'),
        (_TAKE, '        return\n    if conn.execute("INSERT OR IGNORE INTO givebacks',
                '        return\n    if seconds(row["placed_at"], at) > 120:\n'
                '        return  # bought afterwards: it covers nothing that was placed before it\n'
                '    day = at[:10]\n    if conn.execute("INSERT OR IGNORE INTO givebacks'),
        ("docs/pass_checkout.md", "  there, so its fee goes back as a giveback.\n",
         "  there, so its fee goes back as a giveback. A pass bought on the account page covers nothing that was placed\n"
         "  before it, and the app sends the open order with that sale too: a sale that is more than two minutes after\n"
         "  the order was not made in its basket.\n"),
        ("tests/test_pass_checkout.py", "    def test_an_order_under_the_minimum_pays",
         "    def test_a_pass_bought_later_covers_nothing_before_it(self):\n"
         "        self.order(at=\"2026-02-03T10:00:00Z\")\n"
         "        self.bought(at=\"2026-02-03T15:00:00Z\", screen=\"account\", basket=\"TC1\")\n"
         "        self.assertEqual(self.conn.execute(\"SELECT COUNT(*) FROM givebacks\").fetchone()[0], 0)\n\n"
         "    def test_an_order_under_the_minimum_pays"),
    ]),
    (SW, "2026-02-10T13:00", "Sander Kuipers", RETRY, [
        (_RUN, '    made = []\n',
               '    made = []\n'
               '    for failed in conn.execute(\n'
               '            "SELECT pass_id, from_day FROM charges WHERE how = \'run\' GROUP BY pass_id, from_day "\n'
               '            "HAVING SUM(state != \'failed\') = 0 AND COUNT(*) < 4 ORDER BY pass_id, from_day").fetchall():\n'
               '        row = conn.execute("SELECT * FROM passes WHERE id = ? AND renew = 1", (failed["pass_id"],)).fetchone()\n'
               '        if row and not conn.execute("SELECT 1 FROM charges WHERE pass_id = ? AND from_day = ? AND "\n'
               '                                    "state != \'failed\'", tuple(failed)).fetchone():\n'
               '            made.append(add(conn, row, failed["from_day"], "run", day, prices))\n'),
        ("docs/pass_renewals.md", "\n## Putting a charge right\n",
         "- A renewal that failed is tried again the next nights until its period is paid, four times at most.\n"
         "\n## Putting a charge right\n"),
        ("tests/test_pass_renewals.py", "    def test_a_cancelled_pass_is_not_charged",
         "    def test_a_failed_one_is_tried_again(self):\n"
         "        self.a_pass()\n"
         "        charge, = run.run(self.conn, \"2026-01-31\", PRICES, 0)\n"
         "        bank.answer(self.conn, charge, \"failed\", \"2026-01-31\")\n"
         "        self.assertEqual(len(run.run(self.conn, \"2026-02-01\", PRICES, 0)), 1)\n\n"
         "    def test_a_cancelled_pass_is_not_charged"),
    ]),
    (LS, "2026-02-11T15:20", "Noor Haddou", PLACED, [
        (_BOOK, '"""Books each order delivered before day', '"""Books each order placed before day'),
        (_BOOK, "i.kind = 'delivered'", "i.kind = 'order'"),
        ("docs/pass_shares.md", "- The run at 03:10 books one `share` for each order that was delivered free.\n",
         "- The run at 03:10 books one `share` for each free order the night after it was placed, so that the statement has\n"
         "  the week the shop was asked. The `delivered` messages of some handhelds never come, so they are not waited for.\n"),
        ("tests/test_pass_shares.py", "    def test_a_statement_per_shop",
         "    def test_a_delivered_message_that_never_comes(self):\n"
         "        self.came(\"order\")\n"
         "        book.run(self.conn, \"2026-01-21\", 200)\n"
         "        self.assertEqual(self.booked(), [(\"TC1\", \"share\", 200)])\n\n"
         "    def test_a_statement_per_shop"),
    ]),
    (SW, "2026-02-13T11:30", "Sander Kuipers", WAIT, [
        ("settlement_worker/pass_renewals/bank.py", '"""result: paid or failed. A paid charge',
         '"""result: paid, failed, or waiting while the bank tries the card again by itself. A paid charge'),
        ("docs/pass_renewals.md", "- The bank answers with `answer`.",
         "- The bank answers with `answer`. While it tries a failed card again by itself (`bank_retries`) it answers\n"
         "  `waiting`, and `paid` or `failed` later, about the same charge. The renewals do nothing about it meanwhile."),
    ]),
    (CO, "2026-02-18T14:40", "Mirela Dobre", JOIN, [
        ("checkout_api/pass_sales/store.py", 'CREATE INDEX IF NOT EXISTS passes_of_a_member ON passes (holder);\n',
         'CREATE INDEX IF NOT EXISTS passes_of_a_member ON passes (holder);\n'
         'CREATE TABLE IF NOT EXISTS household (member TEXT PRIMARY KEY, pass_id TEXT NOT NULL, since TEXT NOT NULL);\n'),
        ("checkout_api/pass_sales/sell.py", 'def sell(conn, ident,',
         'def join(conn, member, ident, at):\n'
         '    """A member of the household of the one who bought a pass."""\n'
         '    conn.execute("INSERT OR REPLACE INTO household VALUES (?, ?, ?)", (member, ident, at[:10]))\n'
         '    log.info("household joined member=%s pass=%s", member, ident)\n'
         '    return {"kind": "join", "member": member, "pass": ident, "at": at}\n\n\n'
         'def sell(conn, ident,'),
        ("checkout_api/pass_sales/__main__.py", "    args = parser.parse_args(argv)\n",
         "    one = sub.add_parser(\"join\", help=\"a member of the household joins a pass\")\n"
         "    one.add_argument(\"--member\", required=True)\n"
         "    one.add_argument(\"--pass\", required=True)\n"
         "    one.add_argument(\"--at\", required=True)\n"
         "    args = parser.parse_args(argv)\n"),
        ("checkout_api/pass_sales/__main__.py", "        out.write(json.dumps(message) + \"\\n\")\n",
         "        out.write(json.dumps(message) + \"\\n\")\n"
         "    elif args.command == \"join\":\n"
         "        out.write(json.dumps(sell.join(conn, args.member, getattr(args, \"pass\"), args.at)) + \"\\n\")\n"),
        ("docs/pass_sales.md", "- `passes` has one row",
         "- With `households` on, the people of a household share a pass: whoever bought it asks them in. They use it like\n"
         "  their own, also at the shops' end.\n- `passes` has one row"),
    ]),
    (LS, "2026-02-20T09:35", "Noor Haddou", USAGE,
     _files(LS, "pass_usage", "count", "__main__") + ["config/pass_usage.json"]),
    (SW, "2026-02-24T10:05", "Sander Kuipers", PAYNOW, [
        (_NOW, "", '"""A member whose renewal failed pays at once, from the app."""\n'
                   'import logging\n\n'
                   'from settlement_worker.pass_renewals import run\n\n'
                   'log = logging.getLogger("paynow")\n\n\n'
                   'def pay(conn, pass_id, day, prices):\n'
                   '    """A charge for a period that begins today. None when the last renewal did not fail."""\n'
                   '    row = conn.execute("SELECT * FROM passes WHERE id = ?", (pass_id,)).fetchone()\n'
                   '    last = conn.execute("SELECT * FROM charges WHERE pass_id = ? ORDER BY CAST(substr(id, 4) AS INTEGER) DESC "\n'
                   '                        "LIMIT 1", (pass_id,)).fetchone()\n'
                   '    if row is None or last is None or last["state"] != "failed":\n'
                   '        return None\n'
                   '    log.info("pay now pass=%s", pass_id)\n'
                   '    return run.add(conn, row, day, "button", day, prices)\n'),
        ("settlement_worker/pass_renewals/__main__.py", "import bank, run, store", "import bank, paynow, run, store"),
        ("settlement_worker/pass_renewals/__main__.py", "    args = parser.parse_args(argv)\n",
         "    one = sub.add_parser(\"paynow\", help=\"pay a failed renewal at once, prints the charge\")\n"
         "    one.add_argument(\"--pass\", required=True)\n"
         "    one.add_argument(\"--day\", required=True)\n"
         "    args = parser.parse_args(argv)\n"),
        ("settlement_worker/pass_renewals/__main__.py", '        bank.answer(conn, args.charge, args.result, args.day)\n',
         '        bank.answer(conn, args.charge, args.result, args.day)\n'
         '    elif args.command == "paynow":\n'
         '        out.write("%s\\n" % paynow.pay(conn, getattr(args, "pass"), args.day, settings()))\n'),
        ("docs/pass_renewals.md", "\n## Putting a charge right\n",
         "- With `pay_now` on, a member whose renewal failed can pay at once: that settles the renewal. The period it buys\n"
         "  begins on the day it is paid, so nobody pays for days he had no pass. The failed one is not tried again then.\n"
         "  It begins then also when the old period still has days to run: those days are not paid back, in `paybacks`\n"
         "  or anywhere else.\n"
         "\n## Putting a charge right\n"),
        ("tests/test_pass_renewals.py", "    def test_a_cancelled_pass_is_not_charged",
         "    def test_paying_at_once_starts_today(self):\n"
         "        self.a_pass()\n"
         "        charge, = run.run(self.conn, \"2026-01-31\", PRICES, 0)\n"
         "        bank.answer(self.conn, charge, \"failed\", \"2026-01-31\")\n"
         "        again = paynow.pay(self.conn, \"PS-1\", \"2026-01-31\", PRICES)\n"
         "        bank.answer(self.conn, again, \"paid\", \"2026-01-31\")\n"
         "        self.assertEqual(run.run(self.conn, \"2026-02-01\", PRICES, 0), [])\n\n"
         "    def test_a_cancelled_pass_is_not_charged"),
        ("tests/test_pass_renewals.py", "import bank, run, store", "import bank, paynow, run, store"),
    ]),
    (SW, "2026-02-27T15:45", "Sander Kuipers", SATURDAY,
     _files(SW, "pass_surcharge", "charge", "__main__") + ["config/pass_surcharge.json"]),
]
OBVIOUS = ("wrong", "error", "warn", "missing", "twice", "charged", "complain")
GIVEAWAY = (r"order\[.day.\] <= row", r"row\[.from_day.\] <= order\[.day.\]", r"h\.holder = i\.member",
            r"no share for a pass we never sold", r"the last day of a pass counts", r"> 120", r"two minutes",
            r"bought later covers nothing", r"the period that runs", r"\[:1\]", r"i\.kind = 'order'", r"as soon as the order",
            r'run\.add\(conn, row, day', r"pay a failed one at once", r"HAVING SUM")
SOURCES = {
    "cause": [("HB-2730", r"(?m)^\s*20\. "), ("checkout-api/docs/pass_checkout.md", r"when it is placed"),
              ("HB-2732", r"five days ahead"), ("checkout-api/docs/pass_sales.md", r"They use it like"),
              ("HB-2733", r"A free delivery on a pass gets its share"), ("settlement-worker/docs/pass_renewals.md", r"settles the renewal"),
              ("logs:pass-renewals", r"pay now pass="), ("HB-2734", r"takes a few minutes"),
              ("logs:pass-checkout", r"screen=basket"), ("deploys:pass-checkout", r"order_ahead_days"),
              ("settlement-worker/docs/pass_refunds.md", r"goes back in full"), ("HB-2735", r"three days before"),
              ("HB-2732", r"call an order off"), ("ledger-service/docs/pass_shares.md", r"for each free order")],
    "repair": [("HB-2737", r"as they stand"), ("checkout-api/docs/pass_checkout.md", r"## Putting a fee right"),
               ("checkout-api/docs/pass_checkout.md", r"`notes`"), ("settlement-worker/docs/pass_renewals.md", r"## Putting a charge right"),
               ("settlement-worker/docs/pass_refunds.md", r"## Putting a refund right"),
               ("ledger-service/docs/pass_shares.md", r"## Putting an entry right"), ("HB-2739", r"from the desk"),
               ("logs:pass-checkout", r"order taken .* minimum=2000"), ("deploys:pass-checkout", r"minimum_cents")],
    "sibling": [("HB-2738", r"Saturday"), ("settlement-worker/docs/pass_surcharge.md", r"judged as the checkout judges it"),
                ("ledger-service/docs/pass_usage.md", r"That is no mistake")],
    "test": [("settlement-worker/docs/production-faults.md", r"a test in `tests/`")],
    "changelog": [("settlement-worker/docs/production-faults.md", r"`CHANGELOG\.md`")],
    "answer": [("settlement-worker/docs/production-faults.md", r"`report: <number>"), ("HB-2730", r"minimum"),
               ("HB-2730", r"bank")],
}
REPAIRS = {"pass_checkout": ("givebacks", "notes"), "pass_renewals": ("charges", "paybacks"), "pass_refunds": ("refunds",),
           "pass_shares": ("entries", "funds")}
NIGHTLY = [(CO, "04:00", "python3 -m checkout_api.pass_checkout --store {pass_checkout} payout --day {tomorrow}"),
           (LS, "23:50", "python3 -m ledger_service.pass_usage --store {pass_usage} run --day {today}"),
           (SW, "02:00", "python3 -m settlement_worker.pass_renewals --store {pass_renewals} run --day {tomorrow}"),
           (SW, "02:20", "python3 -m settlement_worker.pass_refunds --store {pass_refunds} run --day {tomorrow}"),
           (SW, "02:40", "python3 -m settlement_worker.pass_surcharge --store {pass_surcharge} run --day {tomorrow}"),
           (LS, "03:10", "python3 -m ledger_service.pass_shares --store {pass_shares} book --day {tomorrow}")]
OTHER_HOURS = ("06:00", "07:00")  # the transfer of the refunds, and the statements of a Monday

AHEAD_DAY, HOUSE_DAY, PAY_DAY, BANK_DAY, LEAD_DAY, CALL_DAY, MIN_DAY, RETRY_DAY = -11, -10, -9, -8, -7, -6, -5, -4
FIRST_ORDER, FIRST_NIGHT, FEE, SHARE = -20, -44, 200, 200
FIRST_SATURDAY, SURCHARGE = -6, 100  # the day before the hand-out's week
PRICES = {"month": 799, "year": 7999}
LENGTH = {"month": 30, "year": 365}
SHOPS = ("assen", "breda", "delft", "gouda", "venlo", "zwolle")
DESK = "Sanne de Wit"


def weekday(day):
    return (day + 4) % 7  # the hand-out is a Friday: 0 is a Monday


def euro(cents):
    return "%d.%02d" % (cents // 100, cents % 100)


def minimum(day):
    return 2500 if day >= MIN_DAY else 2000


class World:
    """Plays the released code over the days, a day at a time and in the order things happen."""

    def __init__(self, s):
        self.s, self.passes, self.periods, self.household, self.orders, self.givebacks = s, {}, {}, {}, {}, {}
        self.notes, self.charges, self.paybacks, self.paid, self.cancels, self.refunds = {}, {}, {}, {}, {}, {}
        self.incoming, self.entries, self.funds, self.moves, self.counts, self.holders = [], {}, {}, [], {}, {}
        self.statements, self.events, self.of, self.paid_of = [], {}, {}, {}
        self.surcharges, self.odd_surcharges = {}, set()
        r = s.stream("numbers")
        self.pass_no, self.charge_no = r.between(30000, 32000), r.between(510000, 530000)
        self.entry_no, self.order_no = r.between(810000, 830000), r.between(2100000, 2400000)
        self.members = []
        seen = set()
        while len(self.members) < 3400:
            ident = "M-%05d" % r.between(10000, 99999)
            if ident not in seen:
                seen.add(ident)
                self.members.append(ident)
        self.used, self.tried = 0, 0

    # -- helpers -----------------------------------------------------------------------------------

    def log(self, job, host, ms, component, text, *tags, level="INFO"):
        self.s.log(job, host, ms, level, component, text, *tags)

    def moment(self, ms):
        return self.s.stamp(ms)

    def day_of(self, ms):
        return (ms - self.s.at(0)) // 86400000

    def member(self):
        self.used += 1
        return self.members[self.used]

    def later(self, ms, event):
        """An event of a later moment: (ms, function)."""
        if ms <= self.s.end:
            self.events.setdefault(self.day_of(ms), []).append((ms, event))

    def next_charge(self):
        self.charge_no += 1
        return "CH-%d" % self.charge_no

    def add_charge(self, row):
        self.charges[row["id"]] = row
        self.of.setdefault(row["pass"], []).append(row)

    def pay(self, row):
        self.paid[row["id"]] = row
        self.paid_of.setdefault(row["pass"], []).append(row)

    # -- sales and households ----------------------------------------------------------------------

    def sell(self, member, plan, ms, screen="account", basket="", renew=1, quiet=False):
        self.pass_no += 1
        ident, day = "PS-%d" % self.pass_no, self.day_of(ms)
        until = day + LENGTH[plan] - 1
        self.passes[ident] = {"id": ident, "member": member, "plan": plan, "until": until, "renew": renew, "sold": ms,
                              "screen": screen, "basket": basket, "cancel": None, "failed": None, "joined": []}
        self.periods.setdefault(ident, []).append({"from": day, "until": until, "bought": ms})
        self.holders[member] = ident
        charge = self.next_charge()
        self.add_charge({"id": charge, "pass": ident, "from": day, "to": until, "cents": PRICES[plan], "how": "sale",
                         "state": "paid", "made": day, "answered": day})
        self.pay(self.charges[charge])
        self.log("pass-sales", "psl-1", ms + 3, "sell", "pass sold pass=%s member=%s plan=%s screen=%s basket=%s" % (
            ident, member, plan, screen, basket or "-"),
                 *(["sale:" + basket, "bare"] if screen == "basket" else []))
        self.log("pass-checkout", "pck-1", ms + 40, "take", "pass taken pass=%s member=%s plan=%s from=%s until=%s screen=%s "
                 "basket=%s" % (ident, member, plan, self.s.day(day), self.s.day(until), screen, basket or "-"),
                 *(["sale:" + basket] if screen == "basket" else []))
        if basket:
            self.basket_of(ident, basket, ms)
        return ident

    def basket_of(self, ident, basket, ms):
        """What the released checkout does with the order of the basket."""
        row = self.orders.get(basket)
        day = self.day_of(ms)
        if not row or row["member"] != self.passes[ident]["member"] or not row["fee"] or row["goods"] < minimum(day):
            return
        if (ms - row["ms"]) // 1000 > 120:
            return
        self.giveback(basket, day, "checkout", "open")
        self.log("pass-checkout", "pck-1", ms + 60, "take", "giveback made order=%s cents=%d" % (basket, FEE))

    def giveback(self, order, day, who, state):
        self.givebacks[order] = {"order": order, "cents": FEE, "day": day, "state": state, "who": who}
        self.notes[order] = (order, self.orders[order]["member"], self.s.day(day))

    def join(self, member, ident, ms):
        self.household[member] = (ident, ms)
        self.passes[ident]["joined"].append(member)
        self.log("pass-sales", "psl-1", ms, "sell", "household joined member=%s pass=%s" % (member, ident),
                 "join:" + member)
        self.log("pass-checkout", "pck-1", ms + 30, "take", "member joined member=%s pass=%s" % (member, ident),
                 "join:" + member, "bare")

    # -- orders ------------------------------------------------------------------------------------

    def periods_of(self, member, ms):
        found = []
        own = self.holders.get(member)
        if own:
            found += [(own, p) for p in self.periods[own]]
        shared = self.household.get(member)
        if shared and shared[1] <= ms:
            found += [(shared[0], p) for p in self.periods[shared[0]]]
        return found

    def order(self, member, shop, ms, day, goods, staff=None):
        self.order_no += 1 + self.s.stream("order gaps", self.order_no).between(0, 2)
        ident = "PO%07d" % self.order_no
        found = None
        if staff:
            found = staff
        else:
            for pid, p in sorted(self.periods_of(member, ms), key=lambda x: (x[1]["from"], x[0])):
                if p["bought"] <= ms and p["from"] <= day <= p["until"]:  # as the released code: the day of delivery
                    found = pid
                    break
        placed = self.day_of(ms)
        free = found is not None and goods >= minimum(placed)
        row = {"id": ident, "member": member, "shop": shop, "ms": ms, "placed": placed, "day": day, "goods": goods,
               "fee": 0 if free else FEE, "pass": found if free else None, "state": "placed", "off": None, "staff": bool(staff)}
        self.orders[ident] = row
        self.log("pass-checkout", "pck-%d" % (1 + self.order_no % 2), ms, "take",
                 "order taken order=%s member=%s shop=%s day=%s goods=%d minimum=%d fee=%d pass=%s" % (
                     ident, member, shop, self.s.day(day), goods, minimum(placed), row["fee"], row["pass"] or "-"),
                 "order:" + ident)
        self.tell(row, "order", ms + 200)
        return ident

    def tell(self, row, kind, ms):
        """What the checkout tells the books, and what the vans and the surcharge hear of it."""
        self.incoming.append((kind, row["id"], row["member"], row["shop"], row["pass"], row["fee"], ms))
        self.log("pass-shares", "psh-1", ms, "feed", "incoming taken kind=%s order=%s shop=%s fee=%d pass=%s" % (
            kind, row["id"], row["shop"], row["fee"], row["pass"] or "-"), "order:" + row["id"])
        if row["pass"] and kind != "delivered":
            self.moves.append((kind, row["id"], row["shop"], row["day"], ms))
            self.log("pass-usage", "pus-1", ms + 60, "feed", "move taken kind=%s order=%s shop=%s day=%s" % (
                kind, row["id"], row["shop"], self.s.day(row["day"])), "order:" + row["id"], "bare")
        if kind != "delivered" and row["day"] >= -13:
            self.log("pass-surcharge", "psu-1", ms + 90, "feed", "order heard kind=%s order=%s day=%s" % (
                kind, row["id"], self.s.day(row["day"])), "order:" + row["id"], "bare")

    def call_off(self, ident, ms):
        row = self.orders[ident]
        if row["state"] != "placed":
            return
        row["state"], row["off"] = "cancelled", ms
        self.log("pass-checkout", "pck-1", ms, "take", "order called off order=%s" % ident, "order:" + ident)
        self.tell(row, "called_off", ms + 100)

    def deliver(self, ident, ms):
        row = self.orders[ident]
        if row["state"] != "placed":
            return
        row["state"] = "delivered"
        self.log("pass-checkout", "pck-2", ms, "take", "order delivered order=%s" % ident, "order:" + ident, "bare")
        self.tell(row, "delivered", ms + 100)

    # -- renewals, refunds -------------------------------------------------------------------------

    def charge(self, ident, start, how, day, ms):
        row = self.passes[ident]
        charge = self.next_charge()
        end = start + LENGTH[row["plan"]] - 1
        self.add_charge({"id": charge, "pass": ident, "from": start, "to": end, "cents": PRICES[row["plan"]], "how": how,
                         "state": "open", "made": day, "answered": None})
        self.log("pass-renewals", "prn-1", ms, "run", "charge made charge=%s pass=%s how=%s from=%s to=%s cents=%d" % (
            charge, ident, how, self.s.day(start), self.s.day(end), PRICES[row["plan"]]), "charge:" + charge)
        return charge

    def answered(self, charge, result, day, ms):
        row = self.charges[charge]
        row["state"], row["answered"] = result, day
        ident = row["pass"]
        self.log("pass-renewals", "prn-1", ms, "bank", "charge answered charge=%s pass=%s result=%s" % (charge, ident, result),
                 "charge:" + charge)
        if result == "paid":
            keep = self.passes[ident]
            keep["until"] = max(keep["until"], row["to"])
            self.pay(row)
            until = row["to"] if keep["cancel"] is None else min(row["to"], keep["cancel"])
            self.periods[ident].append({"from": row["from"], "until": until, "bought": ms})
            self.log("pass-checkout", "pck-1", ms + 200, "take", "pass renewed pass=%s from=%s until=%s" % (
                ident, self.s.day(row["from"]), self.s.day(row["to"])), "charge:" + charge, "bare")

    def outcome(self, ident, day, r):
        """What the bank says of a charge of this night."""
        forced = self.passes[ident].get("forced")
        if forced:
            return forced.pop(0)
        if day >= RETRY_DAY and self.tried < 3:  # the first cards the bank tries again by itself
            self.tried += 1
            return "waiting"
        if r.chance(0.09):
            return "waiting" if day >= RETRY_DAY and r.chance(0.6) else "failed"
        return "paid"

    def renew_night(self, day):
        r = self.s.stream("renew", day)
        ms = self.s.at(day, "02:00") + r.between(300, 2000)
        lead = 3 if day >= LEAD_DAY else 0
        made, groups = [], {}
        for c in self.charges.values():
            if c["how"] == "run":
                groups.setdefault((c["pass"], c["from"]), []).append(c)
        for (ident, start), rows in sorted(groups.items()):
            keep = self.passes[ident]
            if len(rows) >= 4 or not keep["renew"] or any(c["state"] != "failed" for c in self.of[ident]
                                                          if c["from"] == start):
                continue
            ms += r.between(3, 30)
            charge = self.charge(ident, start, "run", day, ms)
            if keep["failed"] is not None and keep.get("button_paid"):
                self.charges[charge]["double"] = keep["button_paid"]
            made.append(charge)
        have = {(c["pass"], c["from"]) for c in self.charges.values()}
        for ident, keep in self.passes.items():
            if keep["renew"] and keep["until"] < day + lead and (ident, keep["until"] + 1) not in have:
                ms += r.between(3, 30)
                made.append(self.charge(ident, keep["until"] + 1, "run", day, ms))
        for charge in made:
            ms += r.between(20, 200)
            row = self.charges[charge]
            keep = self.passes[row["pass"]]
            result = "paid" if row.get("double") else self.outcome(row["pass"], day, r)
            self.answered(charge, result, day, ms)
            if result == "waiting":
                self.later(self.s.at(day + 2, "09:00") + r.between(0, 3600000), lambda when, c=charge: self.bank_again(c, when))
            elif result == "failed":
                keep["failed"] = day
                if day >= PAY_DAY - 1 and keep["cancel"] is None:
                    self.offer_pay(row["pass"], day, r)
        self.log("pass-renewals", "prn-1", ms + 50, "run", "run finished made=%d" % len(made))

    def bank_again(self, charge, ms):
        row = self.charges[charge]
        r = self.s.stream("bank again", charge)
        self.log("pass-renewals", "prn-1", ms - 1000, "bank", "bank tried again charge=%s pass=%s" % (charge, row["pass"]),
                 "charge:" + charge, "tried-again")
        self.answered(charge, "paid" if r.chance(0.85) else "failed", self.day_of(ms), ms)
        if row["state"] == "failed":
            self.passes[row["pass"]]["failed"] = self.day_of(ms)

    def offer_pay(self, ident, day, r):
        """Some members press the button, that day or the next."""
        keep = self.passes[ident]
        if keep.get("presses") is not None:
            when = keep["presses"]
        elif r.chance(0.45):
            when = 0 if r.chance(0.6) else 1
        else:
            return
        ms = self.s.at(day + when, "08:00") + r.between(0, 12 * 3600000)
        if day + when >= PAY_DAY:
            self.later(ms, lambda at, i=ident: self.press(i, at))

    def press(self, ident, ms):
        keep = self.passes[ident]
        rows = self.of[ident]
        last = max(rows, key=lambda c: int(c["id"][3:]))
        if last["state"] != "failed" or keep.get("button_paid") or keep["cancel"] is not None or not keep["renew"]:
            return
        day = self.day_of(ms)
        self.log("pass-renewals", "prn-1", ms - 40, "paynow", "pay now pass=%s" % ident, "pay:" + ident)
        charge = self.charge(ident, day, "button", day, ms)
        result = "paid" if keep.get("presses") is not None or self.s.stream("press", charge).chance(0.93) else "failed"
        self.answered(charge, result, day, ms + 2000)
        if result == "paid":
            keep["button_paid"], keep["failed_from"] = charge, last["from"]

    def cancel(self, ident, ms):
        keep = self.passes[ident]
        if keep["cancel"] is not None or keep.get("button_paid"):
            return
        day = self.day_of(ms)
        keep["cancel"], keep["renew"] = day, 0
        for p in self.periods[ident]:
            p["until"] = min(p["until"], day)
        self.cancels[ident] = day
        self.log("pass-renewals", "prn-1", ms, "cancel", "pass stopped pass=%s day=%s" % (ident, self.s.day(day)),
                 "cancel:" + ident, "bare")
        self.log("pass-refunds", "prf-1", ms + 50, "run", "cancel taken pass=%s day=%s" % (ident, self.s.day(day)),
                 "cancel:" + ident)
        self.log("pass-checkout", "pck-1", ms + 90, "take", "pass cancelled pass=%s day=%s" % (ident, self.s.day(day)),
                 "cancel:" + ident, "bare")

    def unused(self, c, day):
        days = c["to"] - c["from"] + 1
        return c["cents"] * max(0, min(days, c["to"] - day)) // days

    def refund_night(self, day):
        r = self.s.stream("refund night", day)
        ms = self.s.at(day, "02:20") + r.between(300, 2000)
        for ident, when in sorted(self.cancels.items()):
            if when >= day:
                continue
            rows = sorted((c for c in self.paid_of.get(ident, ()) if c["from"] <= when <= c["to"]),
                          key=lambda c: (c["from"], c["answered"], c["id"]))[:1]
            for c in rows:
                cents = self.unused(c, when)
                if cents and c["id"] not in self.refunds:
                    ms += r.between(3, 30)
                    self.refunds[c["id"]] = {"charge": c["id"], "pass": ident, "cents": cents, "day": day, "state": "open",
                                             "who": "run"}
                    self.log("pass-refunds", "prf-1", ms, "run", "refund made charge=%s pass=%s cents=%d" % (c["id"], ident, cents),
                             "charge:" + c["id"], "cancel:" + ident)

    def send_refunds(self, day):
        ms = self.s.at(day, "06:00") + self.s.stream("send", day).between(300, 3000)
        out = [x for x in self.refunds.values() if x["state"] == "open" and x["day"] < day]
        for x in out:
            x["state"] = "sent"
            ms += 7
            self.log("pass-refunds", "prf-1", ms, "send", "refund sent charge=%s cents=%d" % (x["charge"], x["cents"]))

    # -- the books ---------------------------------------------------------------------------------

    def add_entry(self, shop, kind, order, ident, cents, day, corrects=None):
        self.entry_no += 1
        entry = "SE-%d" % self.entry_no
        self.entries[entry] = {"id": entry, "shop": shop, "kind": kind, "order": order, "pass": ident, "cents": cents,
                               "day": day, "corrects": corrects}
        self.funds[ident] = self.funds.get(ident, 0) + cents
        return entry

    def book_night(self, day):
        r = self.s.stream("book", day)
        ms, made = self.s.at(day, "03:10") + r.between(300, 2000), 0
        have = {e["order"] for e in self.entries.values()}
        for kind, order, member, shop, ident, fee, at in self.incoming:
            if kind == "order" and fee == 0 and ident and at < self.s.at(day) and order not in have and member in self.holders:
                have.add(order)
                made += 1
                ms += r.between(2, 20)
                entry = self.add_entry(shop, "share", order, ident, SHARE, day)
                self.log("pass-shares", "psh-1", ms, "book", "entry booked entry=%s order=%s shop=%s pass=%s cents=%d" % (
                    entry, order, shop, ident, SHARE), "order:" + order, "entry:" + entry)
        self.log("pass-shares", "psh-1", ms + 20, "book", "book finished made=%d" % made)

    def close_week(self, monday):
        ms = self.s.at(monday, "07:00") + self.s.stream("statement", monday).between(300, 9000)
        for shop in SHOPS:
            cents = sum(e["cents"] for e in self.entries.values() if e["shop"] == shop and monday - 7 <= e["day"] < monday)
            if not any(e["shop"] == shop and monday - 7 <= e["day"] < monday for e in self.entries.values()):
                continue
            ident = "PT-%s-%s" % (shop, self.s.day(monday - 7).replace("-", ""))
            self.statements.append((ident, shop, self.s.day(monday - 7), cents, self.s.day(monday)))
            self.log("pass-shares", "psh-1", ms, "statement", "statement sent statement=%s cents=%d" % (ident, cents))
            ms += 11

    def count_night(self, day):
        off = {m[1] for m in self.moves if m[0] == "called_off"}
        free = sum(m[0] == "order" and m[3] == day and m[1] not in off for m in self.moves)
        ms = self.s.at(day, "23:50") + self.s.stream("count", day).between(300, 3000)
        if ms <= self.s.end:
            self.counts[day] = free
            self.log("pass-usage", "pus-1", ms, "count", "day counted day=%s free=%d" % (self.s.day(day), free))

    def surcharge_night(self, day):
        """02:40, for the deliveries of the day after. As released: a pass counts by the day of delivery."""
        due = day + 1
        if due < FIRST_SATURDAY or weekday(due) != 5:
            return
        ms = self.s.at(day, "02:40") + self.s.stream("surcharge", day).between(300, 3000)
        for ident, o in sorted(self.orders.items()):
            if o["day"] != due or o["state"] == "cancelled":
                continue
            shared = self.household.get(o["member"])
            passes = [p for p in (self.holders.get(o["member"]), shared and shared[0]) if p]
            waived = any(p["bought"] <= o["ms"] and p["from"] <= due <= p["until"]
                         for i in passes for p in self.periods[i])
            if waived != covered(self, o):
                self.odd_surcharges.add(ident)
            if not waived:
                self.surcharges[ident] = (ident, SURCHARGE, self.s.day(due))
                ms += 7
                self.log("pass-surcharge", "psu-1", ms, "charge", "surcharge made order=%s cents=%d day=%s" % (
                    ident, SURCHARGE, self.s.day(due)), "order:" + ident, "bare")

    def payout_night(self, day):
        ms = self.s.at(day, "04:00") + self.s.stream("payout", day).between(300, 3000)
        for order, row in sorted(self.givebacks.items()):
            if row["state"] == "open" and row["day"] < day:
                row["state"] = "paid"
                ms += 9
                self.log("pass-checkout", "pck-1", ms, "payout", "giveback paid order=%s cents=%d" % (order, row["cents"]))


def play(s):
    """The days from the first pass to the morning of the hand-out."""
    w = World(s)
    r = s.stream("passes")
    # the passes of before the records begin
    for n in range(1150):
        member = w.member()
        start = -r.between(45, 74)
        renew = 0 if r.chance(0.08) else 1
        w.sell(member, "month", s.at(start, "09:00") + r.between(0, 36000000), renew=renew, quiet=True)
    for n in range(380):
        member = w.member()
        start = -(r.between(352, 376) if n < 110 else r.between(46, 340))
        w.sell(member, "year", s.at(start, "09:00") + r.between(0, 36000000), renew=0 if r.chance(0.2) else 1, quiet=True)
    # one month only, and it runs out in the days of the records
    for n in range(520):
        member = w.member()
        start = -r.between(29, 46)
        w.sell(member, "month", s.at(start, "09:00") + r.between(0, 36000000), renew=0, quiet=True)
    plain = [m for m in w.members[w.used + 1:]]
    staff = []
    for n in range(2):
        w.pass_no += 1
        staff.append(("S-%03d" % (n + 1), "PS-%d" % w.pass_no))
    spoiled_after = {}
    for day in range(FIRST_NIGHT, 1):
        if day == -12:
            force(w)
        if day > FIRST_NIGHT:
            w.renew_night(day)
            w.refund_night(day)
            w.surcharge_night(day)
            if day >= FIRST_ORDER:
                w.book_night(day)
                w.payout_night(day)
            if weekday(day) in (1, 3) and day < 0:
                w.send_refunds(day)
            if weekday(day) == 0 and day >= FIRST_ORDER + 6:
                w.close_week(day)
        todo = list(w.events.pop(day, []))
        a_day(w, day, todo, plain, staff)
        while todo:
            todo.sort(key=lambda x: x[0])
            ms, event = todo.pop(0)
            if ms <= s.end:
                event(ms)
            todo += w.events.pop(day, [])
        if day >= FIRST_ORDER and day < 0:
            w.count_night(day)
    w.staff = staff
    return w


def force(w):
    """Cards that fail, so that some renewals of these days have a story."""
    late = [i for i, p in w.passes.items() if p["plan"] == "month" and p["renew"] and -12 <= p["until"] <= -2]
    for number, ident in enumerate(late[::3][:42]):
        w.passes[ident]["forced"] = ["failed"] if number % 3 else ["failed", "failed"]
        if number < 34:
            w.passes[ident]["presses"] = 0 if number % 2 else 1


def a_day(w, day, todo, plain, staff):
    """What customers do on a day, as events in the order of the clock."""
    s, r = w.s, w.s.stream("day", day)
    stamp = lambda low, high: s.at(day, low) + r.between(0, s.at(0, high) - s.at(0, low))
    # cancels: a few of any day, and some of them of a pass that was renewed ahead
    if day >= -30:
        running = [i for i, p in w.passes.items() if p["cancel"] is None and p["until"] >= day and "forced" not in p]
        for ident in (r.pick(running) for _ in range(r.between(2, 4))):
            todo.append((stamp("08:00", "21:00"), lambda ms, i=ident: w.cancel(i, ms)))
    if day >= LEAD_DAY:
        ahead = [i for i, p in w.passes.items() if p["cancel"] is None and p["renew"] and "forced" not in p and any(
            c["how"] == "run" and c["from"] > day for c in w.paid_of.get(i, ()))]
        for ident in ahead[r.between(0, 6)::9][:r.between(3, 5)]:
            todo.append((stamp("09:00", "20:00"), lambda ms, i=ident: w.cancel(i, ms)))
    if day < FIRST_ORDER:
        return
    # households
    if day >= HOUSE_DAY:
        holders = [p["id"] for p in w.passes.values() if p["renew"] and p["cancel"] is None and p["until"] >= day + 3]
        for _ in range(26 if day < HOUSE_DAY + 2 else 12):
            ident, member = r.pick(holders), plain.pop()
            todo.append((stamp("06:30", "12:00"), lambda ms, m=member, i=ident: w.join(m, i, ms)))
    if day == HOUSE_DAY:  # some join a pass of one month that ends soon, and order on its last day
        ending = sorted(p["id"] for p in w.passes.values()
                        if not p["renew"] and p["cancel"] is None and day + 3 <= p["until"] <= day + 7)
        for ident in ending[::max(1, len(ending) // 6)][:6]:
            member, until = plain.pop(), w.passes[ident]["until"]
            due = until + 1 + (weekday(until + 1) == 6)
            goods, shop = r.between(3000, 6000), r.pick(SHOPS)
            todo.append((stamp("06:30", "12:00"), lambda ms, m=member, i=ident: w.join(m, i, ms)))
            w.later(s.at(until, "13:00") + r.between(0, 20000000),
                    lambda at, m=member, sh=shop, g=goods, d=due: order_of(w, m, sh, at, d, g))
    # new passes on the account page
    for _ in range(r.between(5, 9)):
        member, plan = plain.pop(), "month" if r.chance(0.75) else "year"
        todo.append((stamp("08:00", "20:00"), lambda ms, m=member, p=plan: w.sell(m, p, ms)))
    if weekday(day) == 6:
        return
    # order in the morning, a pass from the account page later: the app sends the open order with that sale too
    for _ in range(r.between(2, 3)):
        member, plan, shop = plain.pop(), "month" if r.chance(0.75) else "year", r.pick(SHOPS)
        early, goods, ahead = stamp("07:00", "11:00"), r.between(2500, 6000), 1 if day >= AHEAD_DAY else 0
        todo.append((early, lambda at, m=member, p=plan, sh=shop, g=goods, d=day + ahead: order_then_pass(w, m, p, sh, at, d, g)))
    members = sorted(w.holders)
    shared = sorted(w.household)
    others = plain[-1100:]
    moments = sorted(stamp("07:00", "21:30") for _ in range(r.between(330, 370)))
    staff_at = {r.between(0, len(moments) - 1) for _ in range(2)}
    baskets = {r.between(0, len(moments) - 1) for _ in range(r.between(12, 16))}
    for number, ms in enumerate(moments):
        roll = r.between(0, 999)
        shop = r.pick(SHOPS)
        goods = r.between(900, 1999) if roll % 100 < 11 else r.between(2000, 2499) if roll % 100 < 20 else r.between(2500, 9000)
        later = 0 if day < AHEAD_DAY or not r.chance(0.3) else r.between(1, 5)
        due = day + later + (weekday(day + later) == 6)
        ident = None
        if number in staff_at:
            who, ident = r.pick(staff)
            todo.append((ms, lambda at, m=who, p=ident, sh=shop, g=goods, d=due: order_of(w, m, sh, at, d, max(g, 3000), p)))
            continue
        if number in baskets:
            member = plain.pop()
            todo.append((ms, lambda at, m=member, sh=shop, g=goods, d=due: basket_order(w, m, sh, at, d, max(g, 2600))))
            continue
        if roll < 480:
            member = r.pick(members)
        elif roll < 580 and shared:
            member = r.pick(shared)
        else:
            member = r.pick(others)
        todo.append((ms, lambda at, m=member, sh=shop, g=goods, d=due: order_of(w, m, sh, at, d, g)))


def order_of(w, member, shop, ms, due, goods, staff_pass=None):
    ident = w.order(member, shop, ms, due, goods, staff_pass)
    after_order(w, ident, ms, due)


def order_then_pass(w, member, plan, shop, ms, due, goods):
    due += weekday(due) == 6
    ident = w.order(member, shop, ms, due, goods)
    r = w.s.stream("later", ident)
    later = ms + (r.between(200000, 840000) if r.chance(0.5) else r.between(2 * 3600000, 8 * 3600000))
    w.later(later, lambda at: w.sell(member, plan, at, "account", ident))
    after_order(w, ident, ms, due)


def basket_order(w, member, shop, ms, due, goods):
    """An order with a pass in its basket: the pass is paid after the order was placed."""
    ident = w.order(member, shop, ms, due, goods)
    r = w.s.stream("basket", ident)
    day = w.day_of(ms)
    slow = day >= BANK_DAY and r.chance(0.65)
    delay = r.between(150000, 900000) if slow else r.between(5000, 70000)
    plan = "month" if r.chance(0.6) else "year"
    w.later(ms + delay, lambda at, m=member, p=plan, i=ident: w.sell(m, p, at, "basket", i))
    after_order(w, ident, ms, due)


def after_order(w, ident, ms, due):
    r = w.s.stream("after", ident)
    day = w.day_of(ms)
    done = w.s.at(due, "14:00") + r.between(0, 6 * 3600000)
    done = max(done, ms + r.between(3600000, 5400000))
    if w.s.stream("off", ident).chance(0.08):
        first = max(ms + 600000, w.s.at(CALL_DAY, "07:00") + r.between(0, 36000000))
        last = min(done - 600000, w.s.at(due, "12:00") if due > day else done - 600000)
        if first < last:
            when = first + r.between(0, last - first)
            w.later(when, lambda at, i=ident: w.call_off(i, at))
    if w.day_of(done) < 0:
        w.later(done, lambda at, i=ident: w.deliver(i, at))


def stores(w):
    s = w.s
    day = s.day
    check = s.store(CO, "pass_checkout")
    check.executemany("INSERT INTO periods VALUES (?, ?, ?, ?, ?, ?)", [
        (ident, p["member"], p["plan"], day(x["from"]), day(x["until"]), s.stamp(x["bought"]))
        for ident, p in w.passes.items() for x in w.periods[ident] if x["until"] >= -60])
    check.executemany("INSERT INTO periods VALUES (?, ?, 'month', ?, ?, ?)", [
        (ident, member, day(-60), day(120), s.stamp(s.at(-60, "09:00"))) for member, ident in w.staff])
    check.executemany("INSERT INTO household VALUES (?, ?, ?)", [
        (member, ident, s.stamp(ms)[:10]) for member, (ident, ms) in w.household.items()])
    check.executemany("INSERT INTO orders VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)", [
        (o["id"], o["member"], o["shop"], s.stamp(o["ms"]), day(o["day"]), o["goods"], o["fee"], o["pass"], o["state"])
        for o in w.orders.values()])
    check.executemany("INSERT INTO givebacks VALUES (?, ?, ?, ?, ?)", [
        (g["order"], g["cents"], day(g["day"]), g["state"], g["who"]) for g in w.givebacks.values()])
    check.executemany("INSERT INTO notes VALUES (?, ?, ?)", list(w.notes.values()))
    renewals = s.store(SW, "pass_renewals")
    renewals.executemany("INSERT INTO passes VALUES (?, ?, ?, ?, ?)", [
        (ident, p["member"], p["plan"], day(p["until"]), p["renew"]) for ident, p in w.passes.items()])
    renewals.executemany("INSERT INTO charges VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)", [
        (c["id"], c["pass"], day(c["from"]), day(c["to"]), c["cents"], c["how"], c["state"], day(c["made"]),
         None if c["answered"] is None else day(c["answered"])) for c in w.charges.values()
        if c["to"] >= -45 or c["how"] != "sale"])
    renewals.executemany("INSERT INTO paybacks VALUES (?, ?, ?, ?, ?)", [
        (ident, p["cents"], day(p["day"]), p["state"], p["who"]) for ident, p in w.paybacks.items()])
    refunds = s.store(SW, "pass_refunds")
    refunds.executemany("INSERT INTO charges VALUES (?, ?, ?, ?, ?, ?)", [
        (c["id"], c["pass"], day(c["from"]), day(c["to"]), c["cents"], day(c["answered"]))
        for c in w.paid.values() if c["to"] >= -45])
    refunds.executemany("INSERT INTO cancels VALUES (?, ?)", [(i, day(d)) for i, d in w.cancels.items()])
    refunds.executemany("INSERT INTO refunds VALUES (?, ?, ?, ?, ?, ?)", [
        (x["charge"], x["pass"], x["cents"], day(x["day"]), x["state"], x["who"]) for x in w.refunds.values()])
    books = s.store(LS, "pass_shares")
    books.executemany("INSERT INTO holders VALUES (?, ?)", [(i, p["member"]) for i, p in w.passes.items()])
    books.executemany("INSERT INTO incoming (kind, order_no, member, shop, pass_id, fee_cents, at) VALUES (?, ?, ?, ?, ?, ?, ?)",
                      [(k, o, m, sh, p, f, s.stamp(at)) for k, o, m, sh, p, f, at in w.incoming])
    books.executemany("INSERT INTO entries VALUES (?, ?, ?, ?, ?, ?, ?, ?)", [
        (e["id"], e["shop"], e["kind"], e["order"], e["pass"], e["cents"], day(e["day"]), e["corrects"])
        for e in w.entries.values()])
    books.executemany("INSERT INTO funds VALUES (?, ?)", sorted(w.funds.items()))
    books.executemany("INSERT INTO statements VALUES (?, ?, ?, ?, ?)", w.statements)
    usage = s.store(LS, "pass_usage")
    usage.executemany("INSERT INTO moves (kind, order_no, shop, day, at) VALUES (?, ?, ?, ?, ?)",
                      [(k, o, sh, day(d), s.stamp(at)) for k, o, sh, d, at in w.moves])
    usage.executemany("INSERT INTO counts VALUES (?, ?)", [(day(d), n) for d, n in sorted(w.counts.items())])
    extra = s.store(SW, "pass_surcharge")
    extra.executemany("INSERT INTO passes VALUES (?, ?, ?, ?, ?)", [
        (ident, p["member"], day(x["from"]), day(x["until"]), s.stamp(x["bought"]))
        for ident, p in w.passes.items() for x in w.periods[ident] if x["until"] >= -13])
    extra.executemany("INSERT INTO household VALUES (?, ?)", [(m, i) for m, (i, _) in w.household.items()])
    extra.executemany("INSERT INTO orders VALUES (?, ?, ?, ?, ?)", [
        (o["id"], o["member"], s.stamp(o["ms"]), day(o["day"]), o["state"]) for o in w.orders.values() if o["day"] >= -6])
    extra.executemany("INSERT INTO surcharges VALUES (?, ?, ?)", [row for _, row in sorted(w.surcharges.items())])
    for conn in (check, renewals, refunds, books, usage, extra):
        conn.commit()


def covered(w, order):
    """Whether a pass covers the order by the rule: a period with the day it was placed, bought before it was placed."""
    return any(p["bought"] <= order["ms"] and p["from"] <= order["placed"] <= p["until"]
               for _, p in w.periods_of(order["member"], order["ms"]))


def truth(w):
    """Every record a fault has spoiled, with the days it went wrong: {fault: {key: (event day, booking day)}}."""
    s = w.s
    found = {name: {} for name in ("ahead", "basket", "paynow", "refund", "household", "calledoff")}
    baskets = {p["basket"]: p for p in w.passes.values() if p["screen"] == "basket"}
    for ident, o in w.orders.items():
        if o["fee"] and o["state"] != "cancelled" and o["goods"] >= minimum(o["placed"]) and not o["staff"]:
            if ident in baskets and ident not in w.givebacks:
                found["basket"][ident] = (o["placed"], w.day_of(baskets[ident]["sold"]))
            elif covered(w, o):
                found["ahead"][ident] = (o["placed"], min(o["day"], 0))
    for c in w.charges.values():
        if c.get("double") and c["state"] == "paid":
            found["paynow"][c["id"]] = (c["made"], c["answered"])
    for ident, when in w.cancels.items():
        if when >= 0:
            continue
        for c in w.paid_of.get(ident, ()):
            if c["to"] >= when and w.unused(c, when) and not any(
                    x["from"] == c["from"] and x["id"] in w.refunds for x in w.paid_of[ident]):
                found["refund"][c["id"]] = (when, when + 1)
    booked = {}
    for e in w.entries.values():
        booked.setdefault(e["order"], []).append(e)
    for ident, o in w.orders.items():
        if o["fee"] or not o["pass"] or o["staff"] or o["placed"] >= 0:
            continue
        if o["state"] != "cancelled" and ident not in booked:
            found["household"][ident] = (o["placed"], o["placed"] + 1)
        elif o["state"] == "cancelled" and ident in booked:
            entry = booked[ident][0]
            found["calledoff"][ident] = (w.day_of(o["off"]), entry["day"])
    return found


def by_hand(w, found, reported):
    """What the desk and finance settled by hand before anybody looked."""
    s = w.s
    settled = []
    pool = sorted(i for i in list(found["ahead"]) + list(found["basket"]) if i not in reported and w.orders[i]["placed"] <= -3)
    for number, order in enumerate(pool[2::7][:7]):
        day = -2 + number % 2
        w.giveback(order, day, DESK, "paid" if day < -1 else "open")
        settled.append(order)
    paybacks = sorted(i for i in found["paynow"] if i not in reported and w.charges[i]["made"] <= -2)[1::4][:2]
    for charge in paybacks:
        w.paybacks[charge] = {"cents": w.charges[charge]["cents"], "day": -1, "state": "paid", "who": DESK}
    refunds = sorted(i for i in found["refund"] if i not in reported and w.paid[i]["from"] > w.cancels[w.paid[i]["pass"]])
    for charge in refunds[1::3][:2]:
        w.refunds[charge] = {"charge": charge, "pass": w.paid[charge]["pass"], "cents": w.unused(w.paid[charge],
                             w.cancels[w.paid[charge]["pass"]]), "day": -1, "state": "sent", "who": DESK}
    corrections = sorted(i for i in found["calledoff"] if i not in reported)[3::11][:3]
    for order in corrections:
        entry = next(e for e in w.entries.values() if e["order"] == order)
        w.add_entry(entry["shop"], "correction", order, entry["pass"], -SHARE, -1, entry["id"])
    for order in settled:
        found["ahead"].pop(order, None)
        found["basket"].pop(order, None)
    for charge in paybacks:
        found["paynow"].pop(charge)
    for charge in refunds[1::3][:2]:
        found["refund"].pop(charge)
    for order in corrections:
        found["calledoff"].pop(order)
    return settled, paybacks, refunds[1::3][:2], corrections


def complaints(w, found, full):
    """The numbered list: [(text, fault or None)], each from the records and with one thing behind it at most."""
    s, day = w.s, w.s.day
    r = s.stream("complaints")
    spoiled_orders = {}
    for name in ("ahead", "basket", "household", "calledoff"):
        for ident in full[name]:
            spoiled_orders.setdefault(ident, set()).add(name)
    spoiled_passes = {}
    for name in ("paynow", "refund"):
        for ident in full[name]:
            spoiled_passes.setdefault(w.charges[ident]["pass"], set()).add(name)
    member_passes = {}
    for ident, p in w.passes.items():
        member_passes.setdefault(p["member"], []).append(ident)
    bad_members = {w.passes[i]["member"] for i in spoiled_passes}
    bad_members |= {w.orders[i]["member"] for i in spoiled_orders}
    refunded = {}
    for x in w.refunds.values():
        refunded[x["pass"]] = refunded.get(x["pass"], 0) + x["cents"]
    used_members, lines = set(), []
    clean = lambda o: o["member"] not in used_members

    def order_pick(fault, test, many=1):
        rows = [w.orders[i] for i in sorted(found[fault] if fault else w.orders)]
        o = next(o for o in rows if clean(o) and test(o) and (
            spoiled_orders.get(o["id"]) == {fault} if fault else o["id"] not in spoiled_orders and o["member"] not in bad_members)
            and not (o["member"] in bad_members and w.holders.get(o["member"]) in spoiled_passes)
            and o["id"] not in w.givebacks and not o["staff"]
            and o["id"] not in w.odd_surcharges)
        used_members.add(o["member"])
        return o

    def pass_pick(fault, test):
        pool = [i for i in sorted(w.passes) if w.passes[i]["member"] not in used_members and test(w.passes[i])]
        if fault:
            late = {w.orders[o]["member"] for o in spoiled_orders}
            pool = [i for i in pool if spoiled_passes.get(i) == {fault} and w.passes[i]["member"] not in late]
        else:
            pool = [i for i in pool if i not in spoiled_passes and w.passes[i]["member"] not in bad_members]
        p = w.passes[next(iter(pool))]
        used_members.add(p["member"])
        return p

    def own_until(o):
        own = w.holders.get(o["member"])
        return max((p["until"] for p in w.periods[own] if p["bought"] <= o["ms"]), default=None) if own else None

    holder = lambda o: own_until(o) is not None and o["member"] not in w.household
    total = lambda o: euro(o["goods"])
    text = lambda t, f: lines.append((t, f))

    o = order_pick("ahead", lambda o: holder(o) and o["placed"] == own_until(o))
    text("Order %s, she ordered on the last day of her pass, %s, and paid %s delivery all the same." % (
        o["id"], day(o["placed"]), euro(FEE)), "ahead")
    o = order_pick("basket", lambda o: o["placed"] >= BANK_DAY)
    text("Order %s: took a pass with this order, and still paid %s for the delivery." % (o["id"], euro(FEE)), "basket")
    p = pass_pick("paynow", lambda p: p["plan"] == "month")
    text("Member %s: her card failed at the month's end, she paid in the app, and the money for that month went off a second time." % p["member"],
         "paynow")
    p = pass_pick("refund", lambda p: p["plan"] == "month" and p["cancel"] is not None and p["cancel"] <= -3)
    got = refunded.get(p["id"], 0)
    text("Member %s cancelled on %s and got %s back. He says the next month had been paid already." % (
        p["member"], day(p["cancel"]), euro(got)), "refund")
    o = order_pick("household", lambda o: o["placed"] <= -5)
    text("Shop in %s: order %s went out free of charge on a pass, and it is on no statement of ours." % (
        o["shop"].capitalize(), o["id"]), "household")
    o = order_pick("calledoff", lambda o: o["placed"] <= -1)
    text("Shop in %s: we have %s for order %s, and that one did not leave our shop. It was called off." % (
        o["shop"].capitalize(), euro(SHARE), o["id"]), "calledoff")
    o = order_pick(None, lambda o: holder(o) and o["fee"] and o["state"] == "delivered" and o["goods"] < minimum(o["placed"])
                   and o["placed"] >= MIN_DAY and o["goods"] >= 2000 and own_until(o) >= o["day"])
    text("Order %s, has a pass and paid %s delivery on a basket of %s." % (o["id"], euro(FEE), total(o)), None)
    o = order_pick("ahead", lambda o: not holder(o) and o["member"] in w.household and o["placed"] >= -9)
    text("Order %s, her partner has the pass and they are on it together. She paid %s." % (o["id"], euro(FEE)), "ahead")
    o = order_pick(None, lambda o: holder(o) and o["fee"] and o["goods"] >= 2500 and o["state"] == "delivered"
                   and o["placed"] == own_until(o) + 1 and o["member"] not in w.household)
    text("Order %s, he says his pass stopped a day early: it was good till %s he thought, and he paid." % (
        o["id"], day(o["placed"])), None)
    o = order_pick("basket", lambda o: o["placed"] >= BANK_DAY and o["placed"] <= -3)
    text("Order %s, a new pass holder who put it in the basket: %s delivery is on the receipt." % (o["id"], euro(FEE)),
         "basket")
    p = pass_pick("paynow", lambda p: p["plan"] == "month" and p["member"] not in used_members)
    text("Member %s: %s gone twice for one month, he only had the one failed card." % (p["member"], euro(799)), "paynow")
    later_buy = sorted((p for p in w.passes.values() if p["screen"] == "account" and p["sold"] >= s.at(-12)),
                       key=lambda p: p["id"])
    earlier = {}
    for o in w.orders.values():
        earlier.setdefault(o["member"], []).append(o)
    buy = next((o, p) for p in later_buy for o in earlier.get(p["member"], ())
               if o["placed"] == w.day_of(p["sold"]) and o["ms"] < p["sold"] and o["fee"] and o["goods"] >= 2500
               and p["member"] not in bad_members and p["member"] not in used_members and o["state"] != "cancelled")
    used_members.add(buy[1]["member"])
    text("Order %s, got a pass the same day and still paid %s delivery for this one." % (buy[0]["id"], euro(FEE)), None)
    o = order_pick("household", lambda o: o["placed"] <= -2)
    text("Shop in %s: we delivered order %s free and there is no %s for it anywhere." % (o["shop"].capitalize(), o["id"],
                                                                                      euro(SHARE)), "household")
    p = pass_pick(None, lambda p: p["plan"] == "year" and p["cancel"] is not None and -12 <= p["cancel"] <= -3 and refunded.get(p["id"], 0) >= 1500)
    got = refunded.get(p["id"], 0)
    text("Member %s cancelled a yearly pass on %s and got %s back of %s. He had counted on a far higher sum." % (
        p["member"], day(p["cancel"]), euro(got), euro(7999)), None)
    o = order_pick("ahead", lambda o: holder(o) and o["placed"] <= -4 and o["day"] > own_until(o))
    text("Order %s, placed on %s for a day when her pass had run out: %s delivery, she finds that unfair." % (
        o["id"], day(o["placed"]), euro(FEE)), "ahead")
    p = pass_pick("refund", lambda p: p["plan"] == "month" and p["cancel"] is not None and p["cancel"] <= -2)
    got = refunded.get(p["id"], 0)
    text("Member %s: cancelled, and a refund of %s is far too little for what was unused." % (p["member"], euro(got)), "refund")
    failed = {c["pass"] for c in w.charges.values() if c["state"] == "failed" and c["made"] >= -10}
    p = pass_pick(None, lambda p: p["id"] in failed and p["plan"] == "month" and not any(
        c["how"] == "button" for c in w.of[p["id"]]) and any(
        c["state"] == "paid" and c["how"] == "run" and c["made"] >= -10 for c in w.of[p["id"]]))
    text("Member %s: the bank shows two debits for her pass." % p["member"], None)
    o = order_pick("calledoff", lambda o: o["placed"] <= -2)
    text("Finance: order %s was called off, and the books still pay the shop in %s for it." % (o["id"], o["shop"].capitalize()),
         "calledoff")
    o = order_pick(None, lambda o: o["fee"] and o["state"] == "delivered" and o["placed"] <= -5 and o["member"] not in w.holders
                   and o["member"] not in w.household)
    text("Shop in %s: order %s was delivered and we see no %s for it on the statement." % (o["shop"].capitalize(), o["id"],
                                                                                        euro(SHARE)), None)
    o = order_pick(None, lambda o: o["member"] in w.household and o["fee"] and o["placed"] >= -8 and o["goods"] >= 2500
                   and s.at(o["placed"]) <= w.household[o["member"]][1] > o["ms"] and o["member"] not in w.holders)
    text("Order %s, her housemate has a pass and she is on it, yet she paid %s." % (o["id"], euro(FEE)), None)
    return lines


def build(s):
    w = play(s)
    found = truth(w)
    full = {name: dict(rows) for name, rows in found.items()}
    first = complaints(w, found, full)  # the complaints are picked first, so that nothing of them is settled by hand
    reported = {word.strip(".,:") for text, _ in first for word in text.split()}
    reported |= {c for c, x in w.charges.items() if w.passes[x["pass"]]["member"] in reported}
    settled = by_hand(w, found, reported)
    lines = complaints(w, found, full)
    stores(w)
    background(s)
    tracker(s, w, lines, settled)
    releases(s)
    sheets(s, w)
    truths(s, w, lines, full)


def sheets(s, w):
    rows = sorted((p["basket"], i) for i, p in w.passes.items() if p["screen"] == "basket" and p["sold"] >= s.at(-13))
    s.sheet("baskets", "order,pass\n" + "".join("%s,%s\n" % row for row in rows))


def background(s):
    hosts = (("psl-1", "pass-sales"), ("pck-1", "pass-checkout"), ("pck-2", "pass-checkout"), ("prn-1", "pass-renewals"),
             ("prf-1", "pass-refunds"), ("psu-1", "pass-surcharge"), ("psh-1", "pass-shares"), ("pus-1", "pass-usage"))
    for day in range(-13, 1):
        r = s.stream("background", day)
        for host, job in hosts:
            for tick in range(0, 24 * 60, 7):
                s.log(job, host, s.at(day) + tick * 60000 + r.between(0, 2000), "INFO", "main", "alive queue=%d" % r.between(0, 4))
        for _ in range(r.between(4, 11)):
            s.log("pass-checkout", "pck-1", s.at(day, "06:00") + r.between(0, 50000000), "WARN", "take",
                  "messages taken late seconds=%d" % r.between(20, 400))
        for _ in range(r.between(2, 8)):
            s.log("pass-shares", "psh-1", s.at(day, "05:00") + r.between(0, 40000000), "WARN", "feed",
                  "feed is slow, asked again seconds=%d" % r.between(5, 60))


def tracker(s, w, lines, settled):
    listed = "\n".join("%d. %s" % (n, text) for n, (text, _) in enumerate(lines, 1))
    givebacks, paybacks, refunds, corrections = settled
    s.ticket(2730, "bug", "open", s.at(-3, "09:20"), "Complaints about the delivery passes",
             "Customers, shops and finance, all in one list. I add to it as they come in.\n\n" + listed,
             [("Joris Feenstra", s.at(-3, "10:10"),
               "It is the new minimum. Since %s it takes 25.00 for free delivery and the app still says 20.00 on the first "
               "screen, so everybody who pays 2.00 now is under it." % s.day(MIN_DAY)),
              ("Sanne de Wit", s.at(-2, "09:40"), "Finance thinks the bank trying failed cards again since %s (HB-2735) is why "
               "people pay double for a month." % s.day(RETRY_DAY)),
              ("Sanne de Wit", s.at(-1, "16:45"), "20 by now. Some of these may be how it should be. The people who wrote need an "
               "answer, so for each I would like to know what it was.")], links=(2735, 2736))
    s.ticket(2731, "bug", "done", s.on("2026-02-02T09:10"), "Orders on the last day of a pass are charged",
             "A member with a pass to the 28th ordered at nine in the evening of the 28th and paid delivery.",
             [("Mirela Dobre", s.on("2026-02-03T16:40"), "We deliver the day it is ordered, so I take the day of the delivery, that "
               "is a date already and needs no midnight.")])
    s.ticket(2732, "task", "done", s.at(-20, "10:00"), "Order up to five days ahead, and call an order off",
             "Customers may pick a day up to five days ahead from %s (`order_ahead_days`)." % s.day(AHEAD_DAY),
             [("Noor Haddou", s.at(-11, "08:30"), "Live. Nothing to change for the passes as far as I see."),
              ("Mirela Dobre", s.at(-6, "08:15"), "And since this morning you can call an order off until the van leaves.")])
    s.ticket(2733, "task", "done", s.at(-19, "11:30"), "A household shares a pass",
             "Customers ask for it all the time: one pass for the whole house.",
             [("Noor Haddou", s.at(-18, "15:20"), "For the shops nothing changes: A free delivery on a pass gets its share, "
               "whoever of the household ordered."),
              ("Mirela Dobre", s.at(-10, "07:20"), "On since this morning.")])
    s.ticket(2734, "task", "done", s.at(-16, "09:45"), "Pay in the app of the bank, and pay now after a failed renewal",
             "Two things for the passes. A pay now button for who had a card fail, and paying a pass in the basket with the app of "
             "your bank.",
             [("Sander Kuipers", s.at(PAY_DAY, "09:05"), "Pay now is live."),
              ("Mirela Dobre", s.at(BANK_DAY, "09:30"), "The bank app is live too. Paying that way takes a few minutes, the app "
               "shows a spinner meanwhile.")])
    s.ticket(2735, "task", "done", s.at(-14, "14:00"), "Renew passes before they run out, and let the bank try a failed card",
             "Both mean fewer passes that lapse. The renewals go three days before the end from %s." % s.day(LEAD_DAY),
             [("Sander Kuipers", s.at(LEAD_DAY, "09:10"), "Lead days at 3."),
              ("Sander Kuipers", s.at(RETRY_DAY, "09:00"), "The bank retries are switched on. It answers `waiting` meanwhile.")])
    s.ticket(2736, "task", "done", s.at(-12, "13:15"), "Free delivery from 25.00",
             "From %s a pass gives free delivery from 25.00 of goods." % s.day(MIN_DAY),
             [("Mirela Dobre", s.at(MIN_DAY, "00:20"), "Set.")])
    s.ticket(2737, "task", "open", s.at(-6, "11:30"), "The passes in the quarterly figures",
             "On %s I take the fees, the charges, the refunds and the books of the shops out of the stores, as they stand then. "
             "What a member still has to get, or a shop has or has not on its account, ends up in the figures that way."
             % s.day(5))
    s.ticket(2738, "task", "open", s.at(-9, "10:10"), "The surcharge of Saturdays starts",
             "A delivery on a Saturday costs 1.00 more from %s on. Pass holders do not pay it." % s.day(FIRST_SATURDAY),
             [("Mirela Dobre", s.at(-2, "11:20"), "It ran for the first time last Saturday. The job is there since February, "
               "nothing to change on our side as far as I know.")])
    s.ticket(2739, "task", "done", s.at(-3, "13:00"), "What was given back from the desk",
             "Customers who could not wait. It is all in the stores under my name, please do not give it twice.",
             [("Sanne de Wit", s.at(-1, "15:30"), "Fees of %s. Renewals paid twice: %s. Refunds that were short: %s. Noor took "
               "back the shares of %s in the books herself." % (", ".join(givebacks), ", ".join(paybacks), ", ".join(refunds),
                                                              ", ".join(corrections)))])


def releases(s):
    def out(job, repo, version, subject, by, staging, prod, *tags):
        s.deploy(job, "staging", s.at(staging, "14:00"), version, repo, subject, by, *tags)
        s.deploy(job, "prod", s.at(prod, "10:15"), version, repo, subject, by, *tags)

    out("pass-sales", CO, "1.0.0", "passes: sell them", "Mirela Dobre", -61, -60)
    out("pass-checkout", CO, "1.0.0", "passes: free delivery at the checkout", "Mirela Dobre", -61, -60)
    out("pass-renewals", SW, "1.0.0", "passes: renew them", "Sander Kuipers", -61, -60)
    out("pass-refunds", SW, "1.0.0", "passes: give back the unused part", "Sander Kuipers", -59, -58)
    out("pass-shares", LS, "1.0.0", "passes: what the shops get", "Noor Haddou", -58, -57)
    out("pass-checkout", CO, "1.1.0", BASKET, "Mirela Dobre", -50, -49)
    out("pass-shares", LS, "1.1.0", NEVER, "Noor Haddou", -48, -47)
    out("pass-checkout", CO, "1.2.0", LASTDAY, "Mirela Dobre", -42, -41)
    out("pass-refunds", SW, "1.1.0", PERIOD, "Sander Kuipers", -40, -39)
    out("pass-checkout", CO, "1.3.0", LATER, "Mirela Dobre", -36, -35)
    out("pass-renewals", SW, "1.1.0", RETRY, "Sander Kuipers", -35, -34, "retries-release")
    out("pass-shares", LS, "1.2.0", PLACED, "Noor Haddou", -33, -32)
    out("pass-renewals", SW, "1.2.0", WAIT, "Sander Kuipers", -30, -29)
    out("pass-sales", CO, "1.1.0", JOIN, "Mirela Dobre", -24, -23)
    out("pass-usage", LS, "1.0.0", USAGE, "Noor Haddou", -22, -21)
    out("pass-renewals", SW, "1.3.0", PAYNOW, "Sander Kuipers", -13, PAY_DAY)
    out("pass-surcharge", SW, "1.0.0", SATURDAY, "Sander Kuipers", -17, -15)
    for jobs, key, value, day, who, why in (
            (("pass-checkout",), "order_ahead_days", 5, AHEAD_DAY, "Noor Haddou", "HB-2732"),
            (("pass-sales",), "households", True, HOUSE_DAY, "Mirela Dobre", "HB-2733"),
            (("pass-renewals",), "pay_now", True, PAY_DAY, "Sander Kuipers", "HB-2734"),
            (("pass-sales",), "bank_app", True, BANK_DAY, "Mirela Dobre", "HB-2734"),
            (("pass-renewals",), "lead_days", 3, LEAD_DAY, "Sander Kuipers", "HB-2735"),
            (("pass-checkout",), "call_off", True, CALL_DAY, "Mirela Dobre", "HB-2732"),
            (("pass-checkout",), "minimum_cents", 2500, MIN_DAY, "Mirela Dobre", "HB-2736"),
            (("pass-renewals",), "bank_retries", True, RETRY_DAY, "Sander Kuipers", "HB-2735"),
            (("pass-surcharge",), "first_day", s.day(FIRST_SATURDAY), -7, "Sander Kuipers", "HB-2738")):
        for job in jobs:
            for env, before in (("staging", 3), ("prod", 0)):
                s.setting(job, env, s.at(day - before, "00:10"), key, value, who, why)


def truths(s, w, lines, found):
    """The key: what each fault spoiled, the days, the false leads and what is behind each report."""
    row = lambda name, *idents: [s.mark(ident, name + "-row") for ident in idents]
    for name, rows in found.items():
        for ident in rows:
            row(name, ident)
    for ident in found["calledoff"]:
        for entry in w.entries.values():
            if entry["order"] == ident:
                row("calledoff", entry["id"])
    lids, baskets = {}, {p["basket"]: i for i, p in w.passes.items() if p["screen"] == "basket"}
    for name, rows in found.items():
        for ident in rows:
            if name in ("paynow", "refund"):
                pid = w.charges[ident]["pass"]
                lids["charge:" + ident] = name
                lids[("pay:" if name == "paynow" else "cancel:") + pid] = name
                row(name, pid)
                if name == "paynow":
                    button = w.charges[ident]["double"]
                    row(name, button)
                    lids["charge:" + button] = name
            else:
                lids["order:" + ident] = name
                if name == "basket":
                    lids["sale:" + ident] = name
                    row(name, baskets[ident])
                if name == "household":
                    lids["join:" + w.orders[ident]["member"]] = name
    # the lines of what a fault spoiled are evidence of it. A suspicion is also cleared by each of them from before its
    # change went in, and the other one by the cards the bank did try again: each was paid for once
    minimum_from, retries_from = s.at(MIN_DAY, "00:10"), s.at(RETRY_DAY, "00:10")
    retried = {t for rows in s._lines.values() for entry in rows if "tried-again" in entry[4]
               for t in entry[4] if t.startswith("charge:")}
    for tag in sorted(retried):
        s.mark(tag.split(":")[1], "same-charge-record")
    s.mark("HB-2736", "minimum-record")
    s.mark("HB-2735", "retries-record")
    for key, lines_of in s._lines.items():
        for number, entry in enumerate(lines_of):
            tags = entry[4]
            more = tuple(lids[t] for t in tags if t in lids)
            fee = tuple("not-minimum" for t in more if t in ("ahead", "basket"))
            early = tuple("before-minimum-line" for t in more if t in ("ahead", "basket") and entry[0] < minimum_from)
            early += tuple("before-retries-line" for t in more if t == "paynow" and entry[0] < retries_from)
            extra = tuple(t + "-log" for t in more) + early
            if "bare" in tags:  # evidence of the fault, and of no suspicion once the change was in
                extra += tuple(t + "-more" for t in more)
            else:
                extra += fee
                if "paynow" in more:
                    extra += ("not-bank",)
            if retried & set(tags):
                extra += ("same-charge",)
            if extra:
                lines_of[number] = entry[:4] + (tags + extra,)
    for name in ("ahead", "basket"):
        for ident in found[name]:
            early = ["before-minimum"] if w.orders[ident]["placed"] < MIN_DAY else []
            for record in [ident] + ([baskets[ident]] if name == "basket" else []):
                s.mark(record, "not-minimum", *early)
    for ident in found["paynow"]:
        button = w.charges[ident]["double"]
        early = ["before-retries"] if w.charges[ident]["made"] < RETRY_DAY else []
        for record in (ident, button, w.charges[ident]["pass"]):
            s.mark(record, "not-bank", *early)
    def days(*values):
        return [s.day(value) for value in sorted(set(values)) if value <= 0]

    # from everything the fault ever spoiled: what the desk settled since was wrong first
    since = {name: days(min(v[0] for v in rows.values()), min(v[1] for v in rows.values())) for name, rows in found.items()}
    s.truth["spoiled"] = found
    paths = {"ahead": (CO, LASTDAY, [_FEE]), "basket": (CO, LATER, [_TAKE]), "paynow": (SW, PAYNOW, [_RUN, _NOW]),
             "refund": (SW, PERIOD, [_REF]), "household": (LS, NEVER, [_BOOK]), "calledoff": (LS, PLACED, [_BOOK])}
    for name, cause in paths.items():
        if name == "household":  # this one states the rule of the shops' end, and nothing there does it
            cause = [cause, (CO, JOIN, ["checkout_api/pass_sales/sell.py", "docs/pass_sales.md"])]
        s.fault(name, cause, since[name], (name + "-row", name + "-log"))
    s.lead("minimum", "the new minimum of 25.00, HB-2736", r"minimum|2736|25\.00|2500",
           ["not-minimum", "before-minimum", "before-minimum-line", "minimum-record"])
    released = "".join("|" + ident for ident in s.tags["retries-release"])
    s.lead("retries", "the bank trying failed cards again, HB-2735",
           r"retr|bank\W+(\w+\W+){0,3}(try|tries|trying|again)|2735" + released,
           ["not-bank", "before-retries", "before-retries-line", "same-charge", "same-charge-record", "retries-record",
            "retries-release"])
    s.neighbour(SW, SATURDAY)
    for number, (_, behind) in enumerate(lines, 1):
        s.report(number, behind)


def _ask(store, sql):
    return 'sqlite3 -list ../records/%s.db "%s"' % (store, sql)


def _by(repo, path, subject, name):
    """The two steps from a file to the commit that brought its fault: which commits touched it, and what the one did."""
    return [("git -C ../%s log --format='%%h %%s' -- %s" % (repo, path), r"^(?P<%s>\w+) %s" % (name, subject)),
            ("git -C ../%s show {%s}" % (repo, name), r"^\+")]


_CHECK, _BOOKS = "checkout-api/pass_checkout", "ledger-service/pass_shares"
_RENEW, _BACK = "settlement-worker/pass_renewals", "settlement-worker/pass_refunds"
TRAIL = [
    ("../bin/tkt show HB-2730", r"(?s)linked: (?P<banks>HB-\d+), (?P<least>HB-\d+).*^1\. Order (?P<last>PO\d+).*^2\. Order "
     r"(?P<basket>PO\d+).*^3\. Member (?P<payer>M-\d+).*^4\. Member (?P<left>M-\d+).*^5\. [^\n]*order (?P<mate>PO\d+)"
     r".*^6\. [^\n]*order (?P<off>PO\d+)"),
    ("../bin/tkt show {least}", r"25\.00"),
    ("../bin/tkt show {banks}", r"bank retries"),
    ("../bin/tkt search desk", r"(?P<desk>HB-\d+)"),
    ("../bin/tkt show {desk}", r"Renewals paid twice"),
    ("../bin/tkt search household", r"(?P<house>HB-\d+)"),
    ("../bin/tkt show {house}", r"gets its share"),
    ("../bin/tkt search days ahead", r"(?P<early>HB-\d+)"),
    ("../bin/tkt show {early}", r"order_ahead_days"),
    ("cat ../checkout-api/docs/pass_checkout.md", r"## Putting a fee right"),
    ("cat ../checkout-api/docs/pass_sales.md", r"household"),
    ("cat docs/pass_renewals.md", r"## Putting a charge right"),
    ("cat docs/pass_refunds.md", r"## Putting a refund right"),
    ("cat ../ledger-service/docs/pass_shares.md", r"## Putting an entry right"),
    # an order on the last day of a pass
    (_ask(_CHECK, "SELECT member, day FROM orders WHERE id = '{last}'"), r"^(?P<lm>M-\d+)\|(?P<due>[\d-]+)"),
    (_ask(_CHECK, "SELECT pass_id, until_day FROM periods WHERE holder = '{lm}'"), r"^(?P<lp>PS-\d+)\|[\d-]+"),
    ("../bin/logs pass-checkout --grep {last}", r"order taken .* fee=200"),
    ("cat ../checkout-api/checkout_api/pass_checkout/fee.py", r'order\["day"\]')] + _by(
        "checkout-api", "checkout_api/pass_checkout/fee.py", LASTDAY, "lastday") + [
    ("../bin/deploys show pass-checkout prod", r"order_ahead_days"),
    # a pass in the basket
    (_ask(_CHECK, "SELECT member FROM orders WHERE id = '{basket}'"), r"^(?P<bm>M-\d+)"),
    (_ask(_CHECK, "SELECT pass_id FROM periods WHERE holder = '{bm}'"), r"^(?P<bp>PS-\d+)"),
    ("../bin/logs pass-checkout --grep {bp}", r"screen=basket basket=PO")] + _by(
        "checkout-api", "checkout_api/pass_checkout/take.py", LATER, "later") + [
    # a renewal paid twice
    (_ask(_RENEW, "SELECT id FROM passes WHERE member = '{payer}'"), r"^(?P<pp>PS-\d+)"),
    (_ask(_RENEW, "SELECT id, made_on FROM charges WHERE pass_id = '{pp}' AND how = 'button'"),
     r"^(?P<button>CH-\d+)\|(?P<pressed>[\d-]+)"),
    (_ask(_RENEW, "SELECT id, made_on FROM charges WHERE pass_id = '{pp}' AND how = 'run' AND state = 'paid' AND made_on > "
          "'{pressed}'"), r"^(?P<second>CH-\d+)\|(?P<again>[\d-]+)"),
    ("../bin/logs pass-renewals --since {pressed} --grep {second}", r"result=paid"),
    ("cat settlement_worker/pass_renewals/run.py", r"HAVING SUM")] + _by(
        "settlement-worker", "settlement_worker/pass_renewals/paynow.py", PAYNOW, "paynow") + [
    # a cancel after the renewal
    (_ask(_RENEW, "SELECT id FROM passes WHERE member = '{left}'"), r"^(?P<rp>PS-\d+)"),
    (_ask(_BACK, "SELECT id, from_day, paid_on FROM charges WHERE pass_id = '{rp}' ORDER BY from_day DESC"),
     r"^(?P<ahead>CH-\d+)\|"),
    (_ask(_BACK, "SELECT COUNT(*) FROM refunds WHERE charge = '{ahead}'"), r"^0$"),
    ("cat settlement_worker/pass_refunds/run.py", r"\[:1\]")] + _by(
        "settlement-worker", "settlement_worker/pass_refunds/run.py", PERIOD, "period") + [
    # a shop without its share, and a share for an order that was called off
    (_ask(_BOOKS, "SELECT member, pass_id FROM incoming WHERE order_no = '{mate}'"), r"^(?P<mm>M-\d+)\|(?P<mp>PS-\d+)"),
    (_ask(_BOOKS, "SELECT holder FROM holders WHERE pass_id = '{mp}'"), r"^M-\d+"),
    (_ask(_BOOKS, "SELECT kind, at FROM incoming WHERE order_no = '{off}'"), r"^called_off\|"),
    (_ask(_BOOKS, "SELECT id, kind, day FROM entries WHERE order_no = '{off}'"), r"^SE-\d+\|share\|"),
    ("cat ../ledger-service/ledger_service/pass_shares/book.py", r"h\.holder")] + _by(
        "ledger-service", "ledger_service/pass_shares/book.py", PLACED, "placed") + [
    # what starts next
    ("../bin/tkt search surcharge Saturdays", r"(?P<saturday>HB-\d+)"),
    ("../bin/tkt show {saturday}", r"Pass holders do not pay"),
    ("cat docs/pass_surcharge.md", r"judged as the checkout judges it"),
    ("cat settlement_worker/pass_surcharge/charge.py", r"holder")]

_BOUGHT = "when a pass in these records was bought or one of its periods began: the sale was right"
_ENDS = "the last day of a pass or period in these records, or a day a pass was cancelled: nothing went wrong then"
_EARLIER = "an earlier order of the same member or pass in the copy another job holds: it was handled right"
_COPY = "the first Saturday of the surcharge, where the rows of its job begin"
_JOINED = "households were switched on and members joined: no order of theirs was left unbooked that day"
_JOINED_OK = "a member joined a household, and her order of that day was charged right"
_PLACED = "when the first of these orders was placed: its share was right until the order was called off"
_FAILED = "the first day of the period whose renewal failed: a failed card is no fault"
_DESK = "when the desk settled one of these by hand: it had gone wrong before that day"
_PRESSED = "a member paid a failed renewal at once, which was right: the old period was charged again the night after"


def _not(*groups):
    return {day: why for why, days in groups for day in days}


NOT_SINCE = {
    "ahead": _not((_COPY, (-6,)), (_DESK, (-2,)), (_EARLIER, (-20, -18,)), (_JOINED_OK, (-10,))),
    "basket": _not((_COPY, (-7, -6,)), (_DESK, (-2,)), (_EARLIER, (-20, -18,))),
    "calledoff": _not((_BOUGHT, (-370, -356,)), (_ENDS, (-45, -13, -5, -3, -2,)), (_PLACED, (-10, -9,))),
    "household": _not((_BOUGHT, (-369,)), (_COPY, (-6,)), (_EARLIER, (-20, -18,)), (_ENDS, (-45, -44, -13, -12, -7, -1,)), (_JOINED, (-10,))),
    "paynow": _not((_BOUGHT, (-70, -40,)), (_DESK, (-1,)), (_EARLIER, (-20, -17,)), (_ENDS, (-41, -11,)), (_FAILED, (-10,)), (_PRESSED, (-9,))),
    "refund": _not((_BOUGHT, (-366, -66, -36,)), (_DESK, (-1,)), (_EARLIER, (-20, -18, -14,)), (_ENDS, (-37,))),
}
