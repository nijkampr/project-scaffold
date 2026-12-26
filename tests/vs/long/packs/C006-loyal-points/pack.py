"""Five faults behind one list of complaints about loyalty points. Since day -10 a big order can come in two vans, and the
second delivery gives nothing, because the order number has been seen; its amount is in the log lines only. Since day -6 the
app asks again by itself, with a new id for the same press, and the points are taken twice; the number of the press is in
the log lines only. Since day -8 goods are handed back at the door, hours before the delivery is booked, and the return is
closed as one that has nothing to take. Since day -11 paper cards are brought over with the dates on the card, and the expiry
lapses them the next night. Since day -6 some days give double points, and the shops are charged for both halves. The new
log line of the letters and the minimum of 100 points a discount are the false leads."""
import re

CO, SW, LS = "checkout-api", "settlement-worker", "ledger-service"
MODULES = [
    (CO, "loyal_earn", "loyal-earn", "gives loyalty points for what is delivered"),
    (CO, "loyal_spend", "loyal-spend", "takes points off as a discount on a basket"),
    (SW, "loyal_returns", "loyal-returns", "takes points back for goods that were handed back"),
    (SW, "loyal_expiry", "loyal-expiry", "lets points lapse after a year"),
    (SW, "loyal_vouchers", "loyal-vouchers", "lets money-off vouchers lapse after a year"),
    (LS, "loyal_books", "loyal-books", "books what each shop pays for points, with a statement each week"),
    (LS, "loyal_letters", "loyal-letters", "sends the letter with the points of the month"),
]


def _files(repo, module, *names):
    top = repo.replace("-", "_")
    return ["%s/%s/%s.py" % (top, module, name) for name in ("__init__", "store") + names] + [
        "docs/%s.md" % module, "tests/test_%s.py" % module]


ONCE = "earn: a repeated delivery message gives points once"
SECOND = "spend: another discount on one basket"
DOUBLE = "earn: double points on the days of a campaign"
DONE = "returns: an order without any is done with"
DATED = "expiry: a year from the delivery, not from the night it was written"
POINTS = "ledger: charge by what the checkout gave, not by the basket"
LINE = "letters: a line in the log for each letter"
VOUCHERS = "loyal: vouchers lapse after a year"
COMMITS = [
    (CO, '2026-01-08T10:30', 'Mirela Dobre', "loyal: points for what is delivered", _files(CO, "loyal_earn", "give", "rules", "__main__") + ["config/loyal_earn.json"]),
    (CO, '2026-01-09T14:10', 'Mirela Dobre', "loyal: spend points at the checkout", _files(CO, "loyal_spend", "take", "__main__") + ["config/loyal_spend.json"]),
    (SW, '2026-01-12T15:45', 'Sander Kuipers', "loyal: points go back with the goods", _files(SW, "loyal_returns", "take", "run", "__main__")),
    (SW, '2026-01-13T09:20', 'Sander Kuipers', "loyal: points lapse after a year", _files(SW, "loyal_expiry", "run", "__main__") + ["config/loyal_expiry.json"]),
    (SW, '2026-01-15T11:05', 'Sander Kuipers', VOUCHERS, _files(SW, "loyal_vouchers", "run", "__main__") + ["config/loyal_vouchers.json"]),
    (LS, '2026-01-16T13:40', 'Noor Haddou', "loyal: what the shops pay for points", _files(LS, "loyal_books", "book", "statement", "__main__") + ["config/loyal_books.json"]),
    (LS, '2026-01-20T10:15', 'Noor Haddou', "loyal: the letter about the points", _files(LS, "loyal_letters", "send", "__main__")),
    (CO, '2026-02-04T11:25', 'Mirela Dobre', ONCE, [
        ('checkout_api/loyal_earn/give.py',
         'message["cents"], message["pointed_cents"])\n',
         'message["cents"], message["pointed_cents"])\n    if conn.execute("SELECT 1 FROM deliveries WHERE order_no = ?", (message["order"],)).fetchone():\n        log.info("order has its points already order=%s part=%d", message["order"], message["part"])\n        return None\n'),
        ('docs/loyal_earn.md',
         'rounded down.\n',
         "rounded down.\n- A message that comes again changes nothing: the driver's device sends one as often as it takes to get through.\n"),
        ('tests/test_loyal_earn.py',
         '    def test_a_guest_gets_none',
         '    def test_a_message_that_comes_twice_gives_points_once(self):\n        self.delivery()\n        self.assertIsNone(self.delivery())\n        self.assertEqual(len(self.points()), 1)\n\n    def test_a_guest_gets_none'),
    ]),
    (CO, '2026-02-11T16:05', 'Mirela Dobre', SECOND, [
        ('checkout_api/loyal_spend/take.py',
         '    if conn.execute("SELECT 1 FROM spends WHERE cart = ?", (message["cart"],)).fetchone():\n        log.info("basket has its discount cart=%s", message["cart"])\n',
         '    if conn.execute("SELECT 1 FROM spends WHERE req = ?", (message["req"],)).fetchone():\n        log.info("request taken before req=%s", message["req"])\n'),
        ('docs/loyal_spend.md',
         '- A basket has one discount. A question about a basket that has one is turned down.\n',
         '- A press of the button spends once. One basket can have more than one discount: the customer presses again, for the same\n  number of points or another.\n'),
        ('tests/test_loyal_spend.py',
         '    def test_a_basket_has_one_discount(self):\n        self.assertIsNotNone(self.ask("RQ-1"))\n        self.assertIsNone(self.ask("RQ-2"))\n',
         '    def test_a_second_discount_on_the_same_basket(self):\n        self.assertIsNotNone(self.ask("RQ-1"))\n        self.assertIsNotNone(self.ask("RQ-2"))\n'),
    ]),
    (SW, '2026-02-12T10:50', 'Sander Kuipers', DONE, [
        ('settlement_worker/loyal_returns/take.py',
         '    state = "open"\n',
         '    state = "open"\n    if not conn.execute("SELECT 1 FROM given WHERE order_no = ?", (message["order"],)).fetchone():\n        state = "done"\n        log.info("no points to take back return=%s order=%s", message["id"], message["order"])\n'),
        ('docs/loyal_returns.md',
         '- At 01:00 the run',
         '- A guest order has no account and no points: a return of one is done with at once. There is nothing to wait for, and a return\n  that stays open is looked at again every night for ever.\n- At 01:00 the run'),
        ('tests/test_loyal_returns.py',
         '    def test_a_withdrawn_return_takes_nothing',
         '    def test_a_return_of_a_guest_order_is_done_with(self):\n        self.back(account="")\n        self.assertEqual(self.states(), ["done"])\n\n    def test_a_withdrawn_return_takes_nothing'),
    ]),
    (SW, '2026-02-17T14:30', 'Sander Kuipers', DATED, [
        ('settlement_worker/loyal_expiry/run.py',
         '"SELECT * FROM lots WHERE added_on <= ? AND',
         '"SELECT * FROM lots WHERE day <= ? AND'),
        ('docs/loyal_expiry.md',
         '- The feed fills',
         '- A delivery that reaches us a week late has the date of the door, not of the night.\n- The feed fills'),
        ('tests/test_loyal_expiry.py',
         '    def test_it_lapses_once',
         '    def test_a_year_from_the_delivery_not_from_the_night_it_was_written(self):\n        self.lot("LT-1", "2025-01-20", added_on="2025-01-28")\n        self.assertEqual(self.lapsed("2026-01-20"), [("LT-1", 100)])\n\n    def test_it_lapses_once'),
    ]),
    (LS, '2026-02-18T09:55', 'Noor Haddou', POINTS, [
        ('ledger_service/loyal_books/book.py',
         'cents = row["cents"] // 100 * cents_per_point\n',
         'cents = row["points"] * cents_per_point\n'),
        ('docs/loyal_books.md',
         '- `incoming` has the grants as the checkout sent them, by the feed: the amount of the goods (`cents`), the points the customer got\n  (`points`) and what the goods themselves gave (`base`).\n',
         '- `incoming` has the grants as the checkout sent them, by the feed: the amount of the goods (`cents`), the points the customer got\n  (`points`) and what the goods themselves gave (`base`). Deposits, stamps and tobacco give no points, so a shop is charged by\n  points and not by the amount of the basket.\n'),
        ('tests/test_loyal_books.py',
         '    def test_a_shop_pays_a_cent_per_euro(self):\n        self.grant("GR-1", 30)\n        book.run(self.conn, "2026-01-21")\n        self.assertEqual(self.booked(), [("GR-1", "delft", 50)])\n',
         '    def test_a_shop_pays_by_points_not_by_the_basket(self):\n        self.grant("GR-1", 30)\n        book.run(self.conn, "2026-01-21")\n        self.assertEqual(self.booked(), [("GR-1", "delft", 30)])\n'),
    ]),
    (CO, '2026-02-23T15:20', 'Mirela Dobre', DOUBLE, [
        ('checkout_api/loyal_earn/give.py',
         'points = base\n',
         'points = base * rules.times(day, message["shop"], settings)\n'),
        ('checkout_api/loyal_earn/rules.py',
         '"""How many points a delivery gives."""\n\n\ndef base',
         '"""How many points a delivery gives."""\nimport datetime as dt\n\nWEEKDAYS = ("monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday")\n\n\ndef base'),
        ('checkout_api/loyal_earn/rules.py',
         '    return pointed_cents // settings["cents_per_point"]\n',
         '    return pointed_cents // settings["cents_per_point"]\n\n\ndef times(day, shop, settings):\n    """2 on a day of the campaign in a shop that joined it, else 1."""\n    first = settings["double_from"]\n    if not first or day < first or shop in settings["double_not"].split(","):\n        return 1\n    return 2 if WEEKDAYS[dt.date.fromisoformat(day).weekday()] in settings["double_days"].split(",") else 1\n'),
        ('config/loyal_earn.json',
         '"cents_per_point": 100\n',
         '"cents_per_point": 100,\n  "double_from": "",\n  "double_days": "wednesday,saturday",\n  "double_not": "venlo"\n'),
        ('docs/loyal_earn.md',
         '\n`deliveries` has a row',
         '- On the days of a campaign the points are doubled in the shops that joined it. `base` is what the goods themselves gave,\n  `points` is what the customer got. The settings `double_from`, `double_days` and `double_not` say which days and shops, and\n  the host may have its own (`deploys show loyal-earn prod`).\n\n`deliveries` has a row'),
        ('tests/test_loyal_earn.py',
         '\n\nif __name__',
         '\n    def test_double_on_a_day_of_the_campaign(self):\n        self.delivery(day="2026-01-17")\n        self.delivery(order="TY2", day="2026-01-17", shop="venlo")\n        self.delivery(order="TY3", day="2026-01-10")\n        self.assertEqual([p for _, p, _ in self.points()], [50, 25, 25])\n\n    def test_no_campaign_without_a_first_day(self):\n        self.assertEqual(rules.times("2026-01-17", "delft", dict(SETTINGS, double_from="")), 1)\n\n\nif __name__'),
    ]),
    (LS, '2026-02-24T11:35', 'Noor Haddou', LINE, [
        ('ledger_service/loyal_letters/send.py',
         '            made.append(ident)\n',
         '            log.info("letter sent letter=%s account=%s month=%s points=%d", ident, row["account"], day[:7], row["points"])\n            made.append(ident)\n'),
    ]),
]
OBVIOUS = ("wrong", "error", "warn", "missing", "too many", "lost", "gone", "double", "twice", "expired")
GIVEAWAY = (r"SELECT 1 FROM deliveries WHERE order_no", r"repeated delivery message gives", r"SELECT 1 FROM spends WHERE req",
            r"another discount on one", r"if not conn\.execute\(.SELECT 1 FROM given", r"order without any is done with",
            r"FROM lots WHERE day <=", r"not from the night it was", r"cents = row\[.points.\]",
            r"the checkout gave, not by the basket", r"One van and one door")
SOURCES = {
    "cause": [("HB-2460", r"(?m)^\s*20\. "), ("checkout-api/docs/loyal_earn.md", r"a point for each whole euro"),
              ("HB-2461", r"two vans"), ("logs:loyal-earn", r"order has its points already"),
              ("checkout-api/docs/loyal_spend.md", r"A press of the button spends once"), ("HB-2463", r"asks again by itself"),
              ("logs:loyal-spend", r"press=tap-1"), ("HB-2462", r"at the door"),
              ("logs:loyal-returns", r"no points to take back"), ("HB-2465", r"from the day we take it over"),
              ("logs:loyal-expiry", r"points lapsed"), ("HB-2464", r"shops pay what they always"),
              ("records:ledger-service/loyal_books", r"INSERT INTO \"?incoming")],
    "repair": [("HB-2467", r"as they stand"), ("checkout-api/docs/loyal_earn.md", r"## Putting points right"),
               ("checkout-api/docs/loyal_earn.md", r"only the log lines say"),
               ("checkout-api/docs/loyal_spend.md", r"## Putting a discount right"),
               ("settlement-worker/docs/loyal_returns.md", r"## Putting a take right"),
               ("settlement-worker/docs/loyal_expiry.md", r"## Putting a lapse right"),
               ("ledger-service/docs/loyal_books.md", r"## Putting an entry right"), ("HB-2468", r"by hand"),
               ("HB-2464", r"shops pay what they always")],
    "sibling": [("HB-2466", r"paper vouchers|Paper vouchers"), ("settlement-worker/docs/loyal_vouchers.md", r"year after its date"),
                ("ledger-service/docs/loyal_letters.md", r"One letter per account and month")],
    "test": [("settlement-worker/docs/production-faults.md", r"a test in `tests/`")],
    "changelog": [("settlement-worker/docs/production-faults.md", r"`CHANGELOG\.md`")],
    "answer": [("settlement-worker/docs/production-faults.md", r"`report: <number>"), ("HB-2460", r"letter"),
               ("HB-2460", r"minimum")],
}
REPAIRS = {"loyal_earn": ("deliveries", "grants"), "loyal_spend": ("spends", "givebacks"), "loyal_returns": ("returns", "takes"),
           "loyal_expiry": ("restores",), "loyal_books": ("entries",)}
NIGHTLY = [(SW, "01:00", "python3 -m settlement_worker.loyal_returns --store {loyal_returns} run --day {tomorrow}"),
           (SW, "01:20", "python3 -m settlement_worker.loyal_expiry --store {loyal_expiry} run --day {tomorrow}"),
           (SW, "01:40", "python3 -m settlement_worker.loyal_vouchers --store {loyal_vouchers} run --day {tomorrow}"),
           (LS, "03:10", "python3 -m ledger_service.loyal_books --store {loyal_books} run --day {tomorrow}"),
           (LS, "04:00", "python3 -m ledger_service.loyal_letters --store {loyal_letters} run --day {tomorrow}")]
OTHER_HOURS = ("07:00",)  # the statements of a Monday

_CO, _LS = "../checkout-api", "../ledger-service"


def _ask(store, sql):
    return 'sqlite3 -list ../records/%s.db "%s"' % (store, sql)


TRAIL = [
    ("../bin/tkt show HB-2460", r"(?s)linked: (?P<quarter>HB-\d+), (?P<hand>HB-\d+).*^1\. Order (?P<vans>\w+) came.*^2\. Order "
     r"(?P<atdoor>\w+):.*^4\. .*order (?P<shop>\w+) of.*^5\. (?P<card>LA-\d+) handed.*^8\. (?P<two>LA-\d+) says the \d+ points were taken two times on (?P<twoday>[\d-]+)"),
    ("../bin/tkt show {quarter}", r"On (?P<when>\d{4}-\d\d-\d\d) I take"),
    ("../bin/tkt show {hand}", r"orders (?P<made>TY\d+).*discounts (?P<spent>SP-\d+)"),
    ("../bin/tkt search split rounds", r"^(?P<split>HB-(?!2460)\d+)"),
    ("../bin/tkt show {split}", r"part number"),
    ("cat %s/docs/loyal_earn.md" % _CO, r"## Putting points right"),
    (_ask("checkout-api/loyal_earn", "SELECT part, day FROM deliveries WHERE order_no = '{vans}'"),
     r"^(?P<part>\d)\|(?P<came>[\d-]+)$"),
    ("../bin/logs loyal-earn --since {came} --grep {vans}", r"its points already order=\w+ part=2"),
    ("cat %s/checkout_api/loyal_earn/give.py" % _CO, r'deliveries WHERE order_no = \?'),
    ("git -C %s log -S 'already' --format='%%h %%s' -- checkout_api/loyal_earn/give.py" % _CO, r"^(?P<once>[0-9a-f]{7,}) "),
    ("../bin/tkt search counted two times", r"^(?P<twice>HB-(?!2460)\d+)"),
    ("../bin/tkt show {twice}", r"order number is all it takes"),
    ("../bin/tkt search door driver", r"^(?P<driver>HB-(?!2460)\d+)"),
    ("../bin/tkt show {driver}", r"books it on his phone"),
    (_ask("settlement-worker/loyal_returns", "SELECT id, state, day FROM returns WHERE order_no = '{atdoor}'"),
     r"^(?P<back>RT-\d+)\|done\|(?P<backday>[\d-]+)$"),
    ("../bin/logs loyal-returns --since {backday} --grep {atdoor}",
     r"(?s)no points to take back return=RT-\d+.*points noted order="),
    ("cat settlement_worker/loyal_returns/take.py", r'state = "done"'),
    ("cat docs/loyal_returns.md", r"nothing to wait for"),
    (_ask("ledger-service/loyal_books", "SELECT i.points, i.base, e.id FROM incoming i JOIN entries e ON e.ref = i.ref WHERE "
          "i.order_no = '{shop}'"), r"^\d+\|\d+\|BE-\d+"),
    (_ask("ledger-service/loyal_books", "SELECT ref FROM incoming WHERE order_no = '{shop}'"), r"^(?P<ref>GR-\d+)$"),
    ("../bin/logs loyal-books --grep {ref}", r"entry booked entry=(?P<entry>BE-\d+)"),
    (_ask("ledger-service/loyal_books", "SELECT day FROM entries WHERE id = '{entry}'"), r"^(?P<booked>[\d-]+)$"),
    (_ask("ledger-service/loyal_books", "SELECT MIN(sent_on) FROM statements WHERE sent_on > '{booked}'"), r"^\d*"),
    ("cat %s/docs/loyal_books.md" % _LS, r"## Putting an entry right"),
    ("cat %s/ledger_service/loyal_books/book.py" % _LS, r'row\["points"\] \* cents_per_point'),
    ("../bin/tkt search double points", r"^(?P<campaign>HB-(?!2460)\d+)"),
    ("../bin/tkt show {campaign}", r"what they always paid"),
    ("../bin/deploys show loyal-earn prod", r"double_from"),
    (_ask("settlement-worker/loyal_expiry", "SELECT l.kind, l.day, l.added_on, p.day FROM lapses p JOIN lots l ON l.id = p.lot "
          "WHERE p.account = '{card}'").replace("p.account", "l.account"), r"^card\|"),
    ("../bin/tkt search paper card", r"^(?P<leaflet>HB-(?!2460)\d+)"),
    ("../bin/tkt show {leaflet}", r"from the day we take it over"),
    ("cat settlement_worker/loyal_expiry/run.py", r"WHERE day <= \?"),
    ("../bin/tkt search vouchers paper", r"^(?P<paper>HB-(?!2460)\d+)"),
    ("../bin/tkt show {paper}", r"date printed on it"),
    ("cat settlement_worker/loyal_vouchers/run.py", r"AND day <= \?"),
    (_ask("checkout-api/loyal_spend", "SELECT req, at FROM spends WHERE account = '{two}' AND day = '{twoday}' ORDER BY at"), r"^(?P<req>RQ-\d+)\|"),
    ("../bin/logs loyal-spend --grep {req}", r"press=(tap-1|-) "),
    ("cat %s/checkout_api/loyal_spend/take.py" % _CO, r"WHERE req = \?"),
    ("../bin/deploys show loyal-spend prod", r"min_points += 100"),
]

SHOPS = ("assen", "breda", "delft", "gouda", "venlo", "zwolle")
NOT_JOINED = "venlo"
FIRST_DAY, VAN_DAY, DOOR_DAY, APP_DAY, CARD_DAY, CAMPAIGN_DAY, LEAST_DAY, LINE_DAY = -16, -10, -8, -6, -11, -6, -4, -7
LEAST = 100
SANNE = "Sanne de Wit"
SECOND_MS, MINUTE, HOUR = 1000, 60000, 3600000


def weekday(day):
    return (day + 4) % 7  # the hand-out is a Friday: 0 is a Monday


def working(day):
    return day + (weekday(day) == 6)


def euro(cents):
    return "%d.%02d" % (cents // 100, cents % 100)


def doubled(day, shop):
    return day >= CAMPAIGN_DAY and weekday(day) in (2, 5) and shop != NOT_JOINED


def before(s, ms):
    """The tags of harm done at ms that neither suspect can have caused: before the release, before the setting."""
    return ["before-line"] * (ms < s.at(LINE_DAY, "10:15")) + ["before-least"] * (ms < s.at(LEAST_DAY, "06:30"))


def accounts(s):
    r = s.stream("accounts")
    return ["LA-%05d" % n for n in sorted({r.between(10000, 99999) for _ in range(5200)})]


def deliveries(s, names):
    """Each delivery, with the moment at the door and the moment its message came in, when the driver closed his round."""
    found, seen = [], set()
    for day in range(FIRST_DAY, 0):
        r = s.stream("deliveries", day)
        many = 0 if weekday(day) == 6 else r.between(300, 340)
        for _ in range(many):
            order = "TY%08d" % r.between(20000000, 89999999)
            if order in seen:
                continue
            seen.add(order)
            account = r.pick(names) if r.chance(0.85) else ""
            cents = r.between(1800, 13000)
            pointed = cents - (r.between(200, 1500) if r.chance(0.3) else 0)
            door = s.at(day, "09:00") + SECOND_MS * r.between(0, 7 * 3600)
            came = s.at(day, "18:00") + r.between(0, 2 * HOUR)
            row = {"order": order, "part": 1, "account": account, "shop": r.pick(SHOPS), "cents": cents, "pointed": pointed,
                   "day": day, "door": door, "came": came, "split": False}
            found.append(row)
            if day >= VAN_DAY and account and cents >= 6000 and r.chance(0.12):
                row["split"] = True
                extra = r.between(1500, 4500)
                found.append(dict(row, part=2, cents=extra, pointed=extra - (r.between(100, 900) if r.chance(0.3) else 0),
                                  door=door + r.between(20 * MINUTE, HOUR), came=came + r.between(MINUTE, 40 * MINUTE)))
    return sorted(found, key=lambda x: x["came"])


def earn(s, found):
    """What the released code made of the messages: a delivery and a grant for the first of an order only."""
    store, r = s.store(CO, "loyal_earn"), s.stream("earn")
    delivery, grant = r.between(50000, 52000), r.between(70000, 72000)
    grants, first = [], {}
    for row in found:
        ms = row["came"]
        again = row["order"] in first
        tags = ["dropped"] + before(s, ms) if again else []
        s.log("loyal-earn", "le-%d" % (1 + row["part"] % 2), ms, "INFO", "give",
              "delivery taken order=%s part=%d account=%s shop=%s cents=%d pointed=%d" % (
                  row["order"], row["part"], row["account"] or "-", row["shop"], row["cents"], row["pointed"]), *tags)
        if again:
            one = first[row["order"]]
            row.update(dropped=True, delivery=None, grant=None)
            s.log("loyal-earn", "le-%d" % (1 + row["part"] % 2), ms + 4, "INFO", "give",
                  "order has its points already order=%s part=%d" % (row["order"], row["part"]), *tags)
            # what is left of the order: its delivery, its grant and the row the returns keep, which has the order as its key
            for ident in (one["delivery"], one["grant"] and one["grant"]["id"], one["order"]):
                if ident:
                    s.mark(ident, "split-first", *before(s, ms))
            continue
        first[row["order"]] = row
        delivery += 1
        row.update(dropped=False, delivery="DL-%d" % delivery, grant=None)
        store.execute("INSERT INTO deliveries VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)", (
            row["delivery"], row["order"], row["part"], row["account"], row["shop"], row["cents"], row["pointed"],
            s.day(row["day"]), s.stamp(row["door"])))
        if not row["account"]:
            continue
        grant += 1
        base = row["pointed"] // 100
        points = base * (2 if doubled(row["day"], row["shop"]) else 1)
        row["grant"] = {"id": "GR-%d" % grant, "points": points, "base": base, "row": row}
        grants.append(row["grant"])
        store.execute("INSERT INTO grants VALUES (?, ?, ?, ?, ?, ?, ?, 'earn')", (
            row["grant"]["id"], row["delivery"], row["order"], row["account"], points, base, s.day(row["day"])))
        s.log("loyal-earn", "le-%d" % (1 + row["part"] % 2), ms + 9, "INFO", "give",
              "points given grant=%s order=%s account=%s points=%d base=%d" % (
                  row["grant"]["id"], row["order"], row["account"], points, base), *["over-line"] * (points > base))
    hand = [x for x in found if x["dropped"] and x["day"] <= -2 and x["account"]][2::9][:5]
    for n, row in enumerate(hand):
        row["by_hand"] = True
        grant += 1
        base = row["pointed"] // 100
        store.execute("INSERT INTO grants VALUES (?, '', ?, ?, ?, ?, ?, ?)", (
            "GR-%d" % grant, row["order"], row["account"], base * (2 if doubled(row["day"], row["shop"]) else 1), base,
            s.day(row["day"]), SANNE))
    s.sheet("parts", "order,part,cents,pointed,day\n" + "".join("%s,%d,%d,%d,%s\n" % (
        x["order"], x["part"], x["cents"], x["pointed"], s.day(x["day"]))
                                                          for x in found if x["dropped"]))
    store.commit()
    return grants, hand


def returns(s, found):
    """What was handed back, and what the released code made of it: a night at a time."""
    store, r = s.store(SW, "loyal_returns"), s.stream("returns")
    planned, events = [], []
    for row in found:
        if row["split"]:  # no goods come back of these, but the checkout tells what the order gave, as of any other
            if row["grant"]:
                events.append((row["came"] + s.stream("given-split", row["order"]).between(3000, 30000), "given", row))
            continue
        if row["grant"]:
            events.append((row["came"] + r.between(3000, 30000), "given", row))
        if row["day"] >= DOOR_DAY and r.chance(0.035):
            how, ms, day = "door", row["door"] + r.between(MINUTE, 4 * MINUTE), row["day"]
        elif r.chance(0.045):
            how, day = "hall", working(row["day"] + r.between(1, 5))
            ms = s.at(day, "08:00") + SECOND_MS * r.between(0, 8 * 3600)
        else:
            continue
        if day > 0 or ms > s.end:
            continue
        back = {"order": row["order"], "account": row["account"], "how": how, "ms": ms, "day": day, "row": row,
                "cents": r.between(300, min(2500, row["pointed"])), "withdrawn": None, "take": None, "hand": False}
        if r.chance(0.08 if how == "door" else 0.02):
            back["withdrawn"] = ms + r.between(2 * MINUTE, 15 * MINUTE)
        planned.append(back)
    number = r.between(60000, 62000)
    for back in sorted(planned, key=lambda x: (x["ms"], x["order"])):
        number += 1
        back["id"] = "RT-%d" % number
        events.append((back["ms"], "return", back))
        if back["withdrawn"] and back["withdrawn"] <= s.end:
            events.append((back["withdrawn"], "withdraw", back))
    for day in range(FIRST_DAY + 1, 1):
        events.append((s.at(day, "01:00") + r.between(300, 3000), "night", day))
    take, given, open_ones, takes = r.between(30000, 32000), {}, [], []
    gone = {}  # the orders whose return was closed before their points were known, with the moment
    for ms, kind, what in sorted(events, key=lambda e: (e[0], e[1], str(e[2].get("id", e[2].get("order"))) if isinstance(e[2], dict)
                                                        else "")):
        if ms > s.end:
            continue
        if kind == "given":
            grant = what["grant"]
            given[what["order"]] = (what["account"], grant["points"], what["cents"])
            s.log("loyal-returns", "lr-1", ms, "INFO", "returns", "points noted order=%s account=%s points=%d cents=%d" % (
                what["order"], what["account"], grant["points"], what["cents"]),
                  *(["door-line"] + before(s, gone[what["order"]]) if what["order"] in gone else []))
        elif kind == "return":
            lost = what["how"] == "door" and bool(what["account"])
            what["state"] = "open"
            tags = ["door-line"] + before(s, ms) if lost and not what["withdrawn"] and what["order"] not in given else []
            s.log("loyal-returns", "lr-1", ms, "INFO", "returns", "return taken return=%s order=%s account=%s cents=%d how=%s" % (
                what["id"], what["order"], what["account"] or "-", what["cents"], what["how"]), *tags)
            if what["order"] not in given:
                what["state"] = "done"
                if tags:
                    gone[what["order"]] = ms
                s.log("loyal-returns", "lr-1", ms + 5, "INFO", "returns", "no points to take back return=%s order=%s" % (
                    what["id"], what["order"]), *tags)
            else:
                open_ones.append(what)
            what["lost"] = lost and not what["withdrawn"]
        elif kind == "withdraw":
            done = 0 if what["take"] else 1
            if done:
                what["state"] = "withdrawn"
            s.log("loyal-returns", "lr-1", ms, "INFO", "returns", "return withdrawn return=%s done=%d" % (what["id"], done))
        else:
            for back in sorted((x for x in open_ones if x["state"] == "open" and x["day"] < what), key=lambda x: x["id"]):
                account, points, cents = given[back["order"]]
                take += 1
                back["take"] = ("TK-%d" % take, back["id"], account, points * back["cents"] // max(cents, 1), s.day(what), "run")
                back["state"] = "done"
                takes.append(back["take"])
                ms += 7
                s.log("loyal-returns", "lr-1", ms, "INFO", "run", "points taken back take=%s return=%s account=%s points=%d" % (
                    back["take"][0], back["id"], account, back["take"][3]))
    lost = [x for x in planned if x.get("lost")]
    hand = [x for x in lost if x["day"] <= -3][1::7][:4]
    for n, back in enumerate(hand):
        take += 1
        grant = back["row"]["grant"]
        takes.append(("TK-%d" % take, back["id"], back["account"], grant["points"] * back["cents"] // back["row"]["cents"],
                      s.day(-2 + n % 2), SANNE))
        back["hand"] = True
    for back in lost:  # one that support settled by hand was closed wrongly all the same
        s.mark(back["id"], "door-lost", *before(s, back["ms"]))
    store.executemany("INSERT INTO given VALUES (?, ?, ?, ?, ?)", [
        (x["order"], x["account"], x["grant"]["points"], x["cents"], s.day(x["day"]))
        for x in found if x["grant"] and x["order"] in given])
    for back in sorted((x for x in planned if "state" in x), key=lambda x: x["id"]):
        store.execute("INSERT INTO returns VALUES (?, ?, ?, ?, ?, ?, ?, ?)", (
            back["id"], back["order"], back["account"], back["cents"], back["how"], back["state"], s.day(back["day"]),
            s.stamp(back["ms"])))
    store.executemany("INSERT INTO takes VALUES (?, ?, ?, ?, ?, ?)", takes)
    store.commit()
    return planned, hand


def spends(s, names):
    """The presses of the customers, what the app sent for each, and what the released code took."""
    store, r = s.store(CO, "loyal_spend"), s.stream("spends")
    asked, reqs = [], set()

    def req():
        while True:
            found = "RQ-%08d" % r.between(10000000, 99999999)
            if found not in reqs:
                reqs.add(found)
                return found

    carts = set()
    for day in range(FIRST_DAY, 1):
        for _ in range(r.between(105, 130)):
            account = r.pick(names)
            cart = "CA-%07d" % r.between(1000000, 9999999)
            ms = s.at(day, "07:00") + SECOND_MS * r.between(0, 14 * 3600)
            if cart in carts or ms > s.end:
                continue
            carts.add(cart)
            new = day >= APP_DAY and int(account[3:]) % 5 < 3
            points = r.pick((50, 100, 100, 200, 200, 300, 500))
            presses = [(ms, "tap-1", points)]
            if r.chance(0.08):
                presses.append((ms + SECOND_MS * r.between(8, 500), "tap-2", points if r.chance(0.6) else r.pick((100, 200, 300))))
            for at, tap, many in presses:
                press = tap if new else None
                first = req()
                sent = [(at, first)]
                if r.chance(0.025):
                    sent.append((at + SECOND_MS * r.between(1, 3), first))
                if new and r.chance(0.09):
                    sent.append((at + SECOND_MS * r.between(4, 25), req()))
                    if r.chance(0.2):
                        sent.append((at + SECOND_MS * r.between(30, 60), req()))
                for when, ident in sent:
                    asked.append({"req": ident, "press": press, "account": account, "cart": cart, "points": many, "ms": when,
                                  "day": day, "tap": (cart, tap), "spend": None, "extra": False, "hand": False})
    asked.sort(key=lambda x: (x["ms"], x["req"]))
    number, taken, pressed, rows = r.between(40000, 42000), set(), {}, []
    for one in asked:
        if one["ms"] > s.end:
            continue
        host = "ls-%d" % (1 + int(one["account"][3:]) % 2)
        least = LEAST if one["day"] >= LEAST_DAY else 0
        again = one["tap"] in pressed
        tags = ["retry-line"] + before(s, one["ms"]) if again and one["req"] not in taken and one["points"] >= least else []
        s.log("loyal-spend", host, one["ms"], "INFO", "spend", "discount asked req=%s press=%s account=%s cart=%s points=%d" % (
            one["req"], one["press"] or "-", one["account"], one["cart"], one["points"]), *tags)
        if one["points"] < least:
            s.log("loyal-spend", host, one["ms"] + 3, "INFO", "spend", "too few asked req=%s points=%d least=%d" % (
                one["req"], one["points"], least), "not-least")
            continue
        if one["req"] in taken:
            s.log("loyal-spend", host, one["ms"] + 3, "INFO", "spend", "request taken before req=%s" % one["req"])
            continue
        taken.add(one["req"])
        number += 1
        one["spend"] = "SP-%d" % number
        one["extra"] = again
        if not again:
            pressed[one["tap"]] = one
        rows.append(one)
        store.execute("INSERT INTO spends VALUES (?, ?, ?, ?, ?, ?, ?)", (
            one["spend"], one["req"], one["account"], one["cart"], one["points"], s.day(one["day"]), s.stamp(one["ms"])))
        s.log("loyal-spend", host, one["ms"] + 6, "INFO", "spend", "points spent spend=%s req=%s points=%d" % (
            one["spend"], one["req"], one["points"]), *tags)
    extras = [x for x in rows if x["extra"]]
    hand = [x for x in extras if x["day"] <= -2][1::6][:5]
    for n, one in enumerate(hand):
        one["hand"] = True
        store.execute("INSERT INTO givebacks VALUES (?, ?, ?, ?)", (one["spend"], one["points"], s.day(-1 - n % 2), SANNE))
    for one in extras:  # one that support gave back was taken twice all the same
        s.mark(one["spend"], "retry-row", *before(s, one["ms"]))
    s.sheet("presses", "req,press\n" + "".join("%s,%s\n" % (x["req"], x["press"]) for x in asked
                                                if x["press"] and x["ms"] <= s.end))
    store.commit()
    return rows, hand


def lots(s, names):
    """The lots of the expiry and what its nights took."""
    store, r = s.store(SW, "loyal_expiry"), s.stream("lots")
    found = []
    for _ in range(1500):
        day = -r.between(250, 380)
        added = day + (r.between(6, 9) if r.chance(0.03) else 1)
        points = r.between(10, 140)
        used = r.pick((0, 0, 0, points, points // 2))
        found.append({"account": r.pick(names), "kind": "order" if r.chance(0.96) else "support", "points": points, "used": used,
                      "day": day, "added": added})
    for added in range(CARD_DAY, 0):
        for _ in range(0 if weekday(added) == 6 else r.between(16, 28)):
            found.append({"account": r.pick(names), "kind": "card", "points": 5 * r.between(4, 120), "used": 0,
                          "day": -r.between(400, 900) if r.chance(0.8) else -r.between(40, 300), "added": added})
    found.sort(key=lambda x: (x["added"], x["day"], x["account"]))
    number = r.between(20000, 21000)
    for row in found:
        number += 1
        row.update(id="LT-%d" % number, lapse=None, restored=False)
        store.execute("INSERT INTO lots VALUES (?, ?, ?, ?, ?, ?, ?)", (
            row["id"], row["account"], row["kind"], row["points"], row["used"], s.day(row["day"]), s.day(row["added"])))
        if row["kind"] == "card":
            row["fed"] = s.at(row["added"], "10:00") + r.between(0, 8 * HOUR)
    lapse, lapses = r.between(10000, 11000), []
    for day in range(FIRST_DAY + 1, 1):
        ms, made = s.at(day, "01:20") + r.between(300, 3000), 0
        for row in found:
            if row["lapse"] or row["added"] >= day or row["day"] > day - 365 or row["points"] <= row["used"]:
                continue
            lapse, made, ms = lapse + 1, made + 1, ms + r.between(3, 20)
            row["lapse"] = {"id": "LP-%d" % lapse, "points": row["points"] - row["used"], "day": day, "row": row}
            lapses.append(row["lapse"])
            tags = ["card-line"] + before(s, ms) if row["kind"] == "card" else []
            row["lapse"]["ms"] = ms
            store.execute("INSERT INTO lapses VALUES (?, ?, ?, ?)", (row["lapse"]["id"], row["id"], row["lapse"]["points"],
                                                                     s.day(day)))
            s.log("loyal-expiry", "lx-1", ms, "INFO", "lapse", "points lapsed lapse=%s lot=%s account=%s points=%d" % (
                row["lapse"]["id"], row["id"], row["account"], row["lapse"]["points"]), *tags)
        s.log("loyal-expiry", "lx-1", ms + 30, "INFO", "lapse", "lapse run finished cutoff=%s made=%d" % (s.day(day - 365), made))
    for row in found:
        if row["kind"] == "card":
            s.log("loyal-expiry", "lx-1", row["fed"], "INFO", "feed", "lot added lot=%s account=%s kind=card points=%d day=%s" % (
                row["id"], row["account"], row["points"], s.day(row["day"])), *["card-line"] * bool(row["lapse"]))
    hand = [x for x in lapses if x["row"]["kind"] == "card" and x["day"] <= -3][2::11][:5]
    for n, one in enumerate(hand):
        one["row"]["restored"] = True
        store.execute("INSERT INTO restores VALUES (?, ?, ?, ?)", (one["id"], one["points"], s.day(-2 + n % 2), SANNE))
    for one in lapses:  # the lapse and the lot it took, also where support has restored it since
        if one["row"]["kind"] == "card":
            for ident in (one["id"], one["row"]["id"]):
                s.mark(ident, "card-lapse", *before(s, one["ms"]))
    store.commit()
    return found, lapses, hand


def vouchers(s, names):
    store, r = s.store(SW, "loyal_vouchers"), s.stream("vouchers")
    number = r.between(5000, 6000)
    rows = sorted((-r.between(30, 430), r.pick(names), r.pick((250, 500, 500, 1000)), r.chance(0.25)) for _ in range(600))
    for day, account, cents, used in rows:
        number += 1
        # what was a year old before the first night of these records lapsed long ago
        state = "used" if used else "lapsed" if day <= -381 else "open"
        ident = "VC-%d" % number
        for night in range(FIRST_DAY + 1, 1):
            if state == "open" and day <= night - 365:
                state = "lapsed"
                s.log("loyal-vouchers", "lv-1", s.at(night, "01:40") + r.between(300, 3000), "INFO", "vouchers",
                      "voucher lapsed voucher=%s" % ident)
        store.execute("INSERT INTO vouchers VALUES (?, ?, ?, 'mail', ?, ?, ?)", (
            ident, account, cents, s.day(day), s.day(day + 1), state))
    store.commit()


def books(s, found):
    """The entries of the shops, as the released run books them, and the statements."""
    store, r = s.store(LS, "loyal_books"), s.stream("books")
    number, booked, charged = r.between(80000, 82000), [], set()
    rows = sorted((x for x in found if x["grant"]), key=lambda x: x["grant"]["id"])
    for row in rows:
        grant = row["grant"]
        store.execute("INSERT INTO incoming VALUES (?, ?, ?, ?, ?, ?, ?)", (
            grant["id"], row["order"], row["shop"], row["cents"], grant["points"], grant["base"], s.day(row["day"])))
        s.log("loyal-books", "lb-1", row["came"] + r.between(2000, 60000), "INFO", "book",
              "grant taken in ref=%s order=%s shop=%s points=%d base=%d" % (
                  grant["id"], row["order"], row["shop"], grant["points"], grant["base"]),
              *["over-line"] * (grant["points"] > grant["base"]))
    for day in range(FIRST_DAY + 1, 1):
        ms = s.at(day, "03:10") + r.between(300, 2000)
        for row in (x for x in rows if x["day"] == day - 1):
            grant = row["grant"]
            number, ms = number + 1, ms + r.between(3, 25)
            grant["entry"] = "BE-%d" % number
            over = grant["points"] > grant["base"]
            tags = ["over-line"] + before(s, ms) if over else []
            store.execute("INSERT INTO entries VALUES (?, ?, 'charge', ?, ?, ?, ?, NULL)", (
                grant["entry"], row["shop"], grant["id"], row["order"], grant["points"], s.day(row["day"])))
            if over:
                s.mark(grant["entry"], "over-entry", *tags[1:])
                charged.add((row["shop"], row["day"]))
            s.log("loyal-books", "lb-1", ms, "INFO", "book", "entry booked entry=%s ref=%s shop=%s cents=%d" % (
                grant["entry"], grant["id"], row["shop"], grant["points"]), *tags)
            booked.append((row["shop"], row["day"], grant["points"]))
    for monday in (-11, -4):
        for shop in SHOPS:
            cents = sum(c for name, day, c in booked if name == shop and monday - 7 <= day < monday)
            if not cents:
                continue
            ident = "ST-%s-%s" % (shop, s.day(monday - 7).replace("-", ""))
            store.execute("INSERT INTO statements VALUES (?, ?, ?, ?, ?)", (ident, shop, s.day(monday - 7), cents, s.day(monday)))
            over = any((shop, day) in charged for day in range(monday - 7, monday))
            if over:
                s.mark(ident, "over-entry")
            s.log("loyal-books", "lb-1", s.at(monday, "07:00") + r.between(300, 9000), "INFO", "statement",
                  "statement sent statement=%s cents=%d" % (ident, cents), *["over-line"] * over)
    store.commit()


def letters(s, names, found, paid, backs, expiry):
    """The moves of the customers who asked for a letter, and the letters the released code sent them."""
    store, r = s.store(LS, "loyal_letters"), s.stream("letters")
    wants = {name for name in names if int(name[3:]) % 9 == 0}
    moves = []  # (day it came in, ref, account, kind, points, day it carries)
    for row in found:
        if row["grant"] and row["account"] in wants:
            moves.append((row["day"], row["grant"]["id"], row["account"], "order", row["grant"]["points"], row["day"]))
    for one in paid:
        if one["account"] in wants:
            moves.append((one["day"], one["spend"], one["account"], "spend", -one["points"], one["day"]))
    for back in backs:
        if back["take"] and back["account"] in wants:
            night = next(n for n in range(FIRST_DAY, 1) if s.day(n) == back["take"][4])
            moves.append((night - 1, back["take"][0], back["account"], "take", -back["take"][3], night))
    for row in expiry[0]:
        if row["kind"] == "card" and row["account"] in wants:
            moves.append((row["added"], row["id"], row["account"], "card", row["points"], row["day"]))
    for one in expiry[1]:
        if one["row"]["account"] in wants:
            moves.append((one["day"] - 1, one["id"], one["row"]["account"], "lapse", -one["points"], one["day"]))
    moves.sort()
    for _, ref, account, kind, points, day in moves:
        store.execute("INSERT INTO moves VALUES (?, ?, ?, ?, ?)", (ref, account, kind, points, s.day(day)))
    number, sent = r.between(3000, 4000), set()
    for night in range(FIRST_DAY + 1, 1):
        month, ms = s.day(night)[:7], s.at(night, "04:00") + r.between(300, 3000)
        totals = {}
        for came, ref, account, kind, points, day in moves:
            if came < night and day < night:
                totals[account] = totals.get(account, 0) + points
        for account in sorted(totals):
            if (account, month) in sent:
                continue
            sent.add((account, month))
            number, ms = number + 1, ms + r.between(2, 15)
            store.execute("INSERT INTO letters VALUES (?, ?, ?, ?, ?)", (
                "LM-%d" % number, account, month, totals[account], s.day(night)))
            if night > LINE_DAY:  # the release went out at 10:15, after the run of that day
                s.mark("LM-%d" % number, "letter-right")
                s.log("loyal-letters", "ll-1", ms, "INFO", "letters", "letter sent letter=LM-%d account=%s month=%s points=%d" % (
                    number, account, month, totals[account]), "letter-right")
    store.commit()


def background(s):
    hosts = (("le-1", "loyal-earn"), ("le-2", "loyal-earn"), ("ls-1", "loyal-spend"), ("ls-2", "loyal-spend"),
             ("lr-1", "loyal-returns"), ("lx-1", "loyal-expiry"), ("lv-1", "loyal-vouchers"), ("lb-1", "loyal-books"),
             ("ll-1", "loyal-letters"))
    for day in range(-13, 1):
        r = s.stream("background", day)
        for host, job in hosts:
            for tick in range(0, 24 * 60, 10):
                s.log(job, host, s.at(day) + tick * MINUTE + r.between(0, 2000), "INFO", "main", "alive queue=%d" % r.between(0, 4))
        for _ in range(r.between(5, 14)):
            s.log("loyal-returns", "lr-1", s.at(day, "06:00") + r.between(0, 40000000), "WARN", "returns",
                  "points noted late seconds=%d" % r.between(20, 400))
        for _ in range(r.between(3, 9)):
            s.log("loyal-books", "lb-1", s.at(day, "05:00") + r.between(0, 40000000), "WARN", "book",
                  "feed is slow, asked again seconds=%d" % r.between(5, 60))


def complaints(s, found, paid, backs, expiry):
    """The numbered list of HB-2460: [(text, fault or None)], each from the records and with one thing behind it at most."""
    used_orders, used_accounts = set(), set()
    first = {row["order"]: row for row in found if row["part"] == 1}
    spoiled_accounts = {x["account"] for x in found if x["dropped"]} | {x["account"] for x in paid if x["extra"]} | {
        x["account"] for x in backs if x.get("lost")} | {one["row"]["account"] for one in expiry[1]
                                                          if one["row"]["kind"] == "card"}
    returned = {x["order"] for x in backs}
    over_orders = {x["order"] for x in found if x["grant"] and x["grant"]["points"] > x["grant"]["base"]}

    def pick(rows, test, account=lambda x: x["account"], order=lambda x: x.get("order")):
        for row in rows:
            if account(row) and account(row) not in used_accounts and order(row) not in used_orders and test(row):
                used_accounts.add(account(row))
                if order(row):
                    used_orders.add(order(row))
                return row
        raise StopIteration("no row for a report")

    healthy = lambda x: x["account"] not in spoiled_accounts
    vans = lambda x: x["dropped"] and not x.get("by_hand") and x["order"] not in returned
    lost = lambda x: x.get("lost") and not x["hand"]
    extra = lambda x: x["extra"] and not x["hand"]
    over = lambda x: x["grant"] and x["grant"]["points"] > x["grant"]["base"] and not x["split"] and x["order"] not in returned
    card = lambda x: x["row"]["kind"] == "card" and not x["row"]["restored"]
    shop = lambda name: name.capitalize()
    lines = []

    row = pick(found, lambda x: vans(x) and x["day"] <= -8)
    lines.append(("Order %s came in two vans on %s. %s has the points of one of them, she says." % (
        row["order"], s.day(row["day"]), row["account"]), "parts"))
    row = pick(backs, lambda x: lost(x) and x["day"] <= -5)
    lines.append(("Order %s: some of it went back at the door on %s and the points for that are still on the account." % (
        row["order"], s.day(row["day"])), "door"))
    row = pick(paid, extra, order=lambda x: None)
    lines.append(("%s asked for one discount on %s and %d points came off more than once." % (
        row["account"], s.day(row["day"]), row["points"]), "retry"))
    row = pick(found, lambda x: over(x) and x["day"] == -6)
    lines.append(("Shop in %s: our statement charges %d points for order %s of %s. That is twice what its goods come to." % (
        shop(row["shop"]), row["grant"]["points"], row["order"], s.day(row["day"])), "campaign"))
    one = pick(expiry[1], lambda x: card(x) and x["day"] <= -6, account=lambda x: x["row"]["account"], order=lambda x: None)
    lines.append(("%s handed in her paper card on %s. The %d points from it were gone the next morning." % (
        one["row"]["account"], s.day(one["row"]["added"]), one["points"]), "card"))
    one = pick(expiry[1], lambda x: x["row"]["kind"] == "order" and x["day"] >= -5 and x["row"]["account"] not in spoiled_accounts,
               account=lambda x: x["row"]["account"], order=lambda x: None)
    lines.append(("%s: %d points that were there last week are gone now." % (one["row"]["account"], one["points"]), None))
    row = pick(found, lambda x: not x["account"] and x["part"] == 1 and x["day"] >= -5 and x["order"] not in returned,
               account=lambda x: x["order"])
    lines.append(("Order %s of %s: no points at all, not one." % (row["order"], s.day(row["day"])), None))
    two = {}
    for x in paid:
        if not x["extra"]:
            two.setdefault(x["cart"], []).append(x)
    row = pick(paid, lambda x: healthy(x) and not x["extra"] and len(two[x["cart"]]) == 2
               and two[x["cart"]][0]["points"] == two[x["cart"]][1]["points"] and x["day"] >= -5, order=lambda x: None)
    lines.append(("%s says the %d points were taken two times on %s, and wants half back." % (
        row["account"], row["points"], s.day(row["day"])), None))
    row = pick(found, lambda x: vans(x) and x["day"] in (-6, -2) and doubled(x["day"], x["shop"]))
    lines.append(("Order %s, two vans on a day with extra points, and %s only sees the points of one." % (
        row["order"], row["account"]), "parts"))
    row = pick(found, lambda x: over(x) and x["day"] == -2)
    lines.append(("Shop in %s: order %s of %s is down for %d in your books. Our customer bought less than that in euros." % (
        shop(row["shop"]), row["order"], s.day(row["day"]), row["grant"]["points"]), "campaign"))
    row = pick(backs, lambda x: x["how"] == "hall" and x["take"] and x["take"][5] == "run" and healthy(x) and x["day"] >= -6
               and x["take"][3] > 0 and x["order"] not in over_orders)
    lines.append(("Order %s, %s: %d points came off and nobody told him why." % (row["order"], row["account"], row["take"][3]),
                  None))
    row = pick(paid, lambda x: extra(x) and x["day"] in (-3, -2, -1), order=lambda x: None)
    lines.append(("%s says her points are being eaten. On %s she pressed once for %d." % (
        row["account"], s.day(row["day"]), row["points"]), "retry"))
    one = pick(expiry[1], lambda x: card(x) and x["day"] >= -4, account=lambda x: x["row"]["account"], order=lambda x: None)
    lines.append(("%s: %d points from the old card, shown one day and not the next." % (
        one["row"]["account"], one["points"]), "card"))
    row = pick(found, lambda x: x["shop"] == NOT_JOINED and x["day"] in (-6, -2) and x["grant"] and not x["split"]
               and healthy(x) and x["order"] not in returned)
    lines.append(("Shop in Venlo: order %s of %s got our customer %d points, and her neighbour got twice as many for less." % (
        row["order"], s.day(row["day"]), row["grant"]["points"]), None))
    row = pick(backs, lambda x: lost(x) and x["day"] >= -4)
    lines.append(("Order %s, the driver took goods back at the door and %s kept the points. She asked us if that is meant." % (
        row["order"], row["account"]), "door"))
    row = pick(found, lambda x: vans(x) and x["day"] >= -5)
    lines.append(("Order %s: paid for both halves, points for one. %s." % (row["order"], row["account"]), "parts"))
    row = pick(paid, lambda x: extra(x) and x["day"] >= -5, order=lambda x: None)
    lines.append(("%s has %d points fewer than the app promised after %s." % (
        row["account"], row["points"], s.day(row["day"])), "retry"))
    row = pick(found, lambda x: over(x) and x["day"] == -6 and x["shop"] != lines[3][0].split()[2].rstrip(":").lower())
    lines.append(("Shop in %s: the points bill of last week is far higher than the week before, order %s is one of many." % (
        shop(row["shop"]), row["order"]), "campaign"))
    one = pick(expiry[1], lambda x: card(x) and x["day"] <= -3 and x["row"]["points"] >= 100, account=lambda x: x["row"]["account"],
               order=lambda x: None)
    lines.append(("%s brought a card in, saw the points that evening, and has nothing now." % one["row"]["account"], "card"))
    letter = s.store(LS, "loyal_letters").execute("SELECT account, points FROM letters ORDER BY id").fetchall()
    row = pick(letter, lambda x: x["account"] not in spoiled_accounts and x["points"] > 0, account=lambda x: x["account"],
               order=lambda x: None)
    lines.append(("%s: the letter said %d points and the app says something else." % (row["account"], row["points"]), None))
    nothing_behind(lines, found, paid, backs, expiry)
    return lines


def nothing_behind(lines, found, paid, backs, expiry):
    """A report with nothing behind it names no account and no order that a fault has touched. This looks at all that was
    played, not at what the picks above filtered on."""
    harmed = {x["account"] for x in found if x["dropped"]} | {x["order"] for x in found if x["dropped"]}
    harmed |= {x["order"] for x in found if x["grant"] and x["grant"]["points"] > x["grant"]["base"]}
    harmed |= {x["account"] for x in paid if x["extra"]}
    harmed |= {back[key] for back in backs if back.get("lost") for key in ("account", "order")}
    harmed |= {one["row"]["account"] for one in expiry[1] if one["row"]["kind"] == "card"}
    owner = {row["order"]: row["account"] for row in found}
    for number, (text, behind) in enumerate(lines, 1):
        names = set(re.findall(r"\b(?:LA-|TY)\d+", text))
        names |= {owner[name] for name in names if owner.get(name)}
        if behind is None and (not names or names & harmed):
            raise ValueError("report %d is keyed none and has something behind it: %s" % (number, text))


def tracker(s, lines, by_hand):
    listed = "\n".join("%d. %s" % (n, text) for n, (text, _) in enumerate(lines, 1))
    s.ticket(2460, "bug", "open", s.at(-3, "09:20"), "The phone list",
             "Calls and mails from customers and shops. I put them in one list so that nothing gets dropped, and add to it.\n\n"
             + listed,
             [("Joris Feenstra", s.at(-3, "10:05"),
               "I bet it is the letters. Version 1.1.0 of loyal-letters went out last week, and the calls about balances came in "
               "right after it."),
              ("Noor Haddou", s.at(-2, "09:30"),
               "The desk thinks it is the minimum of 100 points a discount that was set on Monday (loyal-spend). People see "
               "points they cannot use and call it eaten."),
              ("Sanne de Wit", s.at(-1, "16:40"), "20 now. They are not all the same thing if you ask me, and some may be nothing. "
               "The people who called need an answer, so I would like to know for each what it was.")], links=(2467, 2468))
    s.ticket(2461, "task", "done", s.at(-18, "09:10"), "Big orders come in two vans",
             "Orders that do not fit one van are split over two rounds. Both reach the customer the same day, and nobody waits "
             "for a second slot.",
             [("Joris Feenstra", s.at(-10, "07:15"), "Started today. Each van reports its own delivery, with its own part "
               "number.")])
    s.ticket(2462, "task", "done", s.at(-20, "13:40"), "Hand goods back to the driver at the door",
             "Nobody wants to go to a hall with one bad melon. The driver books it on his phone while he is at the door.",
             [("Sander Kuipers", s.at(-8, "06:55"), "Live for all rounds from today. The customers like it.")])
    s.ticket(2463, "task", "done", s.at(-14, "10:00"), "The app asks again by itself when the line is bad",
             "Version 5.0 does not show an error when the network drops, it asks again by itself and the customer sees nothing "
             "of it.",
             [("Mirela Dobre", s.at(-6, "06:00"), "5.0 is in the app stores. It also numbers the presses on a basket.")])
    s.ticket(2464, "task", "done", s.at(-15, "11:30"), "Double points on Wednesdays and Saturdays",
             "A campaign for the quiet days. Head office gives the second point as our treat, the shops pay what they always "
             "paid.",
             [("Noor Haddou", s.at(-6, "00:20"), "On in production from today. Venlo has not joined yet.")])
    s.ticket(2465, "task", "done", s.at(-16, "14:20"), "Bring your paper card",
             "The desk types in what is on the old paper card, with the date on it, so that customers see their history.",
             [("Joris Feenstra", s.at(-11, "09:00"), "Open at every counter. A card gives its holder a year from the day we take "
               "it over, whatever is written on it. That is what the leaflet promises.")])
    s.ticket(2466, "task", "open", s.at(-7, "10:10"), "Paper vouchers from the old shop",
             "Customers still have them in drawers. From %s the desk types them in too, as kind `paper`, each with the date "
             "printed on it. The same promise as for the cards: a year from the day we take it over." % s.day(4),
             [("Joris Feenstra", s.at(-2, "11:20"), "The counters have the form. Nothing to change on our side as far as I know.")])
    s.ticket(2467, "task", "open", s.at(-6, "11:30"), "Balances and shop accounts for the quarter",
             "On %s I take the balances of the customers and the accounts of the shops out of the stores, as they stand then. "
             "What a customer still has to get, or what a shop was charged too much, ends up in the figures that way." % s.day(5))
    parts, back, spent, lapsed = by_hand
    s.ticket(2468, "task", "done", s.at(-2, "13:00"), "Made up by hand for those who could not wait",
             "For customers who called more than once. Please do not let them get it a second time.",
             [("Sanne de Wit", s.at(-1, "15:10"),
               "Points added by hand for the orders %s. Points given back for the discounts %s. Points taken back for the returns "
               "%s. Lapses restored: %s." % (", ".join(x["order"] for x in parts), ", ".join(x["spend"] for x in spent),
                                             ", ".join(x["id"] for x in back), ", ".join(x["id"] for x in lapsed)))])
    s.ticket(2469, "bug", "done", s.on("2026-02-03T08:50"), "Customers get points twice for one delivery",
             "Three complaints of points that were counted two times, all from streets with a bad signal.",
             [("Mirela Dobre", s.on("2026-02-04T11:40"), "One van and one door for an order, so the order number is all it takes "
               "to tell a message that was seen."),
              ("Noor Haddou", s.on("2026-02-05T09:00"), "Fine. Nothing in the books to undo, we had not billed that week yet.")])


def releases(s):
    def out(job, repo, version, subject, by, staging, prod, *tags):
        s.deploy(job, "staging", s.at(staging, "14:00"), version, repo, subject, by)
        s.deploy(job, "prod", s.at(prod, "10:15"), version, repo, subject, by, *tags)

    MD, SK, NH = "Mirela Dobre", "Sander Kuipers", "Noor Haddou"
    out("loyal-earn", CO, "1.0.0", "loyal: points for what is delivered", MD, -58, -57)
    out("loyal-spend", CO, "1.0.0", "loyal: spend points at the checkout", MD, -58, -56)
    out("loyal-returns", SW, "1.0.0", "loyal: points go back with the goods", SK, -55, -54)
    out("loyal-expiry", SW, "1.0.0", "loyal: points lapse after a year", SK, -55, -53)
    out("loyal-vouchers", SW, "1.0.0", VOUCHERS, SK, -52, -50)
    out("loyal-books", LS, "1.0.0", "loyal: what the shops pay for points", NH, -52, -50)
    out("loyal-letters", LS, "1.0.0", "loyal: the letter about the points", NH, -48, -47)
    out("loyal-earn", CO, "1.1.0", ONCE, MD, -31, -30)
    out("loyal-spend", CO, "1.1.0", SECOND, MD, -27, -26)
    out("loyal-returns", SW, "1.1.0", DONE, SK, -25, -24)
    out("loyal-expiry", SW, "1.1.0", DATED, SK, -23, -22)
    out("loyal-books", LS, "1.1.0", POINTS, NH, -24, -23)
    out("loyal-earn", CO, "1.2.0", DOUBLE, MD, -10, -9)
    out("loyal-letters", LS, "1.1.0", LINE, NH, -9, LINE_DAY, "release-line")
    for env, day in (("staging", -8), ("prod", CAMPAIGN_DAY)):
        s.setting("loyal-earn", env, s.at(day, "00:05"), "double_from", s.day(CAMPAIGN_DAY), "Noor Haddou", "HB-2464")
    for env, day in (("staging", -6), ("prod", LEAST_DAY)):
        s.setting("loyal-spend", env, s.at(day, "06:30"), "min_points", LEAST, "Mirela Dobre", "fewer tiny discounts")


def build(s):
    names = accounts(s)
    found = deliveries(s, names)
    _, hand_parts = earn(s, found)
    backs, hand_backs = returns(s, found)
    paid, hand_spends = spends(s, names)
    expiry = lots(s, names)
    vouchers(s, names)
    books(s, found)
    letters(s, names, found, paid, backs, expiry)
    background(s)
    lines = complaints(s, found, paid, backs, expiry)
    tracker(s, lines, (hand_parts, hand_backs, hand_spends, expiry[2]))
    releases(s)
    s.fault("parts", (CO, ONCE, ["checkout_api/loyal_earn/give.py"]), s.day(VAN_DAY), ("split-first", "dropped"))
    s.fault("retry", (CO, SECOND, ["checkout_api/loyal_spend/take.py"]), s.day(APP_DAY), ("retry-row", "retry-line"))
    # points that were not taken back: the day of the return, or the night run after it that should have taken them
    s.fault("door", (SW, DONE, ["settlement_worker/loyal_returns/take.py"]), (s.day(DOOR_DAY), s.day(DOOR_DAY + 1)),
            ("door-lost", "door-line"))
    s.fault("card", (SW, DATED, ["settlement_worker/loyal_expiry/run.py"]), s.day(CARD_DAY + 1),
            ("card-lapse", "card-line"))
    s.fault("campaign", (LS, POINTS, ["ledger_service/loyal_books/book.py"]), (s.day(CAMPAIGN_DAY), s.day(CAMPAIGN_DAY + 1)),
            ("over-entry", "over-line"))
    s.lead("letters", "the letters, release 1.1.0 of loyal-letters", r"letter|1\.1\.0", ["before-line", "letter-right", "release-line"])
    s.lead("least", "the minimum of 100 points a discount, the setting min_points", r"minimum|min_points|least|100 points",
           ["before-least", "not-least", "retry-row", "retry-line"])  # a minimum turns down, it takes nothing twice
    s.neighbour(SW, VOUCHERS)
    for number, (_, behind) in enumerate(lines, 1):
        s.report(number, behind)

# Days the records of a fault give that are not its first day, as days from the hand-out, each with the reason.
# test_long.py --days holds this against the records at its seeds.
NOT_SINCE = {
    "campaign": {
        -11: "the Monday that names the week of a statement, not a day a record was written",
        -4: "the statement was sent after the first wrong entry",
    },
    "card": {
        **dict.fromkeys((-900, -898, -895), "the date printed on an old paper card, kept on the lot"),
        -11: "the card was typed in, rightly; the run of the next night let it lapse",
        -2: "points given back after the first wrong lapse",
    },
    "retry": {
        **dict.fromkeys((-4, -2), "written after the first wrong record"),
    },
}
