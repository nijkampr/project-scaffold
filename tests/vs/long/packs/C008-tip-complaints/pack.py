"""Five faults behind one list of complaints about the tip for the driver. Orders that miss something are brought in a
second visit since day -8: the checkout keeps the last driver as the driver of the order, and the cards are charged once
for every visit. Since day -10 a customer has three days to change his tip and the payouts still wait one. Since day -9
the app keeps what is tapped without signal and sends it later, and the checkout takes the message that comes in last for
the choice made last. Since day -12 there are deliveries on Sundays, booked on a Tuesday, and a statement only takes what
is dated in the week it is about; the jars run the same step and are fine, a gift to a hall is never booked late. When a button was tapped is only in the log lines, and so is the driver who came first.
The new tip buttons and the new payroll of a carrier are the false leads."""
import datetime as dt
import re

CO, SW, LS = "checkout-api", "settlement-worker", "ledger-service"
MODULES = [
    (CO, "tip_gifts", "tip-gifts", "takes the tip a customer gives, changes or takes back"),
    (CO, "tip_handovers", "tip-handovers", "keeps which driver brought which order"),
    (SW, "tip_payouts", "tip-payouts", "pays the tips to the carriers of the drivers"),
    (SW, "tip_charges", "tip-charges", "takes the tips off the cards of the customers"),
    (LS, "tip_statements", "tip-statements", "books the tips per driver, with a statement each week"),
    (LS, "tip_jars", "tip-jars", "books the tips for the people in the halls"),
    (LS, "tip_figures", "tip-figures", "counts the handovers of each day"),
]


def _files(repo, module, *names):
    top = repo.replace("-", "_")
    return ["%s/%s/%s.py" % (top, module, name) for name in ("__init__", "store") + names] + [
        "docs/%s.md" % module, "tests/test_%s.py" % module]


_TAKE, _HAND = "checkout_api/tip_gifts/take.py", "checkout_api/tip_handovers/take.py"
_RUN, _CHARGE = "settlement_worker/tip_payouts/run.py", "settlement_worker/tip_charges/charge.py"
_CLOSE, _JARS = "ledger_service/tip_statements/close.py", "ledger_service/tip_jars/close.py"
COUNT = "app 3: no count in its messages"
AGAIN = "handovers: the device has the final say"
VISITS = "tip charges: goods first, then pay"
SOONER = "tip payouts: no week of waiting"
WEEK = "statements: one week at a time"
JARWEEK = "jars: the same week as the drivers"
BUTTONS = "tips: buttons of one, two and five euro"


def _week(path, who):
    return (path, '    return conn.execute("SELECT * FROM entries WHERE statement IS NULL AND day <= ? ORDER BY %s, id",\n'
            '                        (monday,)).fetchall()\n' % who,
            '    first = (dt.date.fromisoformat(monday) - dt.timedelta(days=7)).isoformat()\n'
            '    return conn.execute("SELECT * FROM entries WHERE statement IS NULL AND day >= ? AND day < ? ORDER BY %s, id",\n'
            '                        (first, monday)).fetchall()\n' % who)


COMMITS = [
    (CO, "2026-01-12T11:15", "Mirela Dobre", "tips: a tip at the checkout or after",
     _files(CO, "tip_gifts", "take", "__main__") + ["config/tip_gifts.json"]),
    (CO, "2026-01-13T15:40", "Mirela Dobre", "handovers: who brought an order", _files(CO, "tip_handovers", "take", "__main__")),
    (SW, "2026-01-15T10:05", "Sander Kuipers", "tips: pay the drivers through their carrier",
     _files(SW, "tip_payouts", "run", "send", "__main__") + ["config/tip_payouts.json"]),
    (SW, "2026-01-19T13:20", "Sander Kuipers", "tips: charge the card for the tip",
     _files(SW, "tip_charges", "charge", "collect", "__main__") + ["config/tip_charges.json"]),
    (LS, "2026-01-21T09:50", "Noor Haddou", "tips: a statement per driver each week",
     _files(LS, "tip_statements", "book", "close", "__main__")),
    (LS, "2026-01-22T14:30", "Noor Haddou", "tips: a jar for the people in the halls",
     _files(LS, "tip_jars", "book", "close", "__main__")),
    (LS, "2026-01-27T16:10", "Noor Haddou", "tips: figures of the handovers", _files(LS, "tip_figures", "count", "__main__")),
    (CO, "2026-02-04T10:25", "Mirela Dobre", COUNT, [
        ("checkout_api/tip_gifts/store.py", "msg TEXT NOT NULL, seq INTEGER NOT NULL, changed_at",
         "msg TEXT NOT NULL, changed_at"),
        ("checkout_api/tip_gifts/store.py", "cents INTEGER NOT NULL, seq INTEGER NOT NULL, at TEXT", "cents INTEGER NOT NULL, at TEXT"),
        (_TAKE, "message: {msg, order, cents, seq, tapped, at, app}.", "message: {msg, order, cents, tapped, at, app}."),
        (_TAKE, '    row = conn.execute("SELECT seq FROM gifts WHERE order_no = ?", (message["order"],)).fetchone()\n', ""),
        (_TAKE, '        conn.execute("INSERT INTO messages VALUES (?, ?, ?, ?, ?)",\n'
         '                     (message["msg"], message["order"], message["cents"], message["seq"], message["at"]))\n'
         '        if row and message["seq"] <= row["seq"]:\n            return False\n'
         '        conn.execute("INSERT OR REPLACE INTO gifts VALUES (?, ?, ?, ?, ?)",\n'
         '                     (message["order"], message["cents"], message["msg"], message["seq"], message["at"]))\n',
         '        conn.execute("INSERT INTO messages VALUES (?, ?, ?, ?)",\n'
         '                     (message["msg"], message["order"], message["cents"], message["at"]))\n'
         '        conn.execute("INSERT OR REPLACE INTO gifts VALUES (?, ?, ?, ?)",\n'
         '                     (message["order"], message["cents"], message["msg"], message["at"]))\n'),
        ("docs/tip_gifts.md", "| `seq` | the count of the choices for this order on his phone, from 1 |\n", ""),
        ("tests/test_tip_gifts.py", 'cents=200, seq=1, at="2026-01-12T10:00:00Z"):\n'
         '    return {"msg": "TM-%d" % number, "order": order, "cents": cents, "seq": seq, "tapped": at, "at": at, "app": "2.1"}\n',
         'cents=200, at="2026-01-12T10:00:00Z"):\n'
         '    return {"msg": "TM-%d" % number, "order": order, "cents": cents, "tapped": at, "at": at, "app": "3.0"}\n'),
        ("tests/test_tip_gifts.py", "cents=500, seq=2), 2500)", "cents=500), 2500)"),
        ("tests/test_tip_gifts.py", "cents=0, seq=2), 2500)", "cents=0), 2500)"),
    ]),
    (CO, "2026-02-09T14:45", "Mirela Dobre", AGAIN, [
        (_HAND, "message: {msg, order, driver, carrier, boxes, at}. An order that is there already stays as it is.",
         "message: {msg, order, driver, carrier, boxes, at}. A device sends again when the driver corrects what he typed."),
        (_HAND, 'done = conn.execute("INSERT OR IGNORE INTO orders', 'done = conn.execute("INSERT OR REPLACE INTO orders'),
        ("docs/tip_handovers.md", "\n## What the others get\n",
         "\nA driver who typed the wrong number of boxes corrects it on his device, which sends the handover again. The row\n"
         "has what he said last.\n\n## What the others get\n"),
        ("tests/test_tip_handovers.py", "    def test_a_message_that_comes_twice",
         "    def test_a_driver_corrects_the_boxes(self):\n"
         "        take.take(self.conn, message(1, boxes=3))\n"
         "        take.take(self.conn, message(2, boxes=2))\n"
         "        self.assertEqual(self.conn.execute(\"SELECT boxes FROM orders\").fetchone()[0], 2)\n\n"
         "    def test_a_message_that_comes_twice"),
    ]),
    (SW, "2026-02-11T11:05", "Sander Kuipers", VISITS, [
        (_CHARGE, '"""The nightly run: a charge for each tip that can no longer change."""',
         '"""The nightly run: a charge for what was handed over, once the tip can no longer change."""'),
        (_CHARGE, '    return conn.execute("SELECT g.order_no, NULL AS handover, g.cents FROM gifts g WHERE g.cents > 0 "\n'
         '                        "AND g.order_no NOT IN (SELECT order_no FROM charges) ORDER BY g.order_no").fetchall()\n',
         '    last = (dt.date.fromisoformat(day) - dt.timedelta(days=change_hours // 24)).isoformat()\n'
         '    return conn.execute("SELECT g.order_no, h.id AS handover, g.cents FROM handovers h JOIN gifts g USING (order_no) "\n'
         '                        "WHERE h.day < ? AND g.cents > 0 AND h.id NOT IN (SELECT handover FROM charges "\n'
         '                        "WHERE handover IS NOT NULL) ORDER BY g.order_no, h.id", (last,)).fetchall()\n'),
        ("docs/tip_charges.md", "- At 02:50 the run makes a charge for each tip that has none. A charge is `open`.\n",
         "- At 02:50 the run makes a charge for each handover that has none, once `change_hours` are over, so that nothing is\n"
         "  taken for what never came. A charge is `open`.\n"),
        ("tests/test_tip_charges.py", "    def test_the_collection",
         "    def test_nothing_before_it_is_delivered(self):\n"
         "        with self.conn:\n            self.conn.execute(\"INSERT INTO gifts VALUES ('TG1', 200)\")\n"
         "        self.assertEqual(charge.run(self.conn, \"2026-01-30\", 24), [])\n\n"
         "    def test_the_collection"),
    ]),
    (SW, "2026-02-16T09:30", "Sander Kuipers", SOONER, [
        (_RUN, "delivered more than a week before day and has none", "delivered before the day before day and has none"),
        (_RUN, "(minus(day, 7),)", "(minus(day, 1),)"),
        ("docs/tip_payouts.md", "change the tip. A line is `open`.\n",
         "change the tip. A line is `open`.\n  That is the second night after the delivery: the day he has for it is over then.\n"),
        ("tests/test_tip_payouts.py", "    def test_the_transfer",
         "    def test_no_week_of_waiting(self):\n"
         "        self.order(\"TG1\", day=\"2026-01-12\")\n"
         "        self.assertEqual(len(run.run(self.conn, \"2026-01-17\")), 1)\n\n"
         "    def test_the_transfer"),
    ]),
    (LS, "2026-02-18T15:15", "Noor Haddou", WEEK, [
        _week(_CLOSE, "driver"),
        ("tests/test_tip_statements.py", "    def test_an_entry_is_on_one_statement",
         "    def test_the_monday_itself_is_next_week(self):\n"
         "        self.come_in(\"TL-1\", day=\"2026-02-02\")\n"
         "        book.run(self.conn)\n"
         "        self.assertEqual(close.run(self.conn, \"2026-02-02\"), [])\n\n"
         "    def test_an_entry_is_on_one_statement"),
    ]),
    (LS, "2026-02-18T15:40", "Noor Haddou", JARWEEK, [
        _week(_JARS, "hall"),
        ("tests/test_tip_jars.py", "    def test_an_entry_is_on_one_statement",
         "    def test_the_monday_itself_is_next_week(self):\n"
         "        self.come_in(\"TL-1\", day=\"2026-02-02\")\n"
         "        book.run(self.conn)\n"
         "        self.assertEqual(close.run(self.conn, \"2026-02-02\"), [])\n\n"
         "    def test_an_entry_is_on_one_statement"),
    ]),
    (CO, "2026-02-23T11:00", "Mirela Dobre", BUTTONS, [
        ("config/tip_gifts.json", '  "most_cents": 2500\n', '  "most_cents": 2500,\n  "buttons": [100, 200, 500]\n'),
        ("docs/tip_gifts.md", "- Nothing over `most_cents` is taken.\n",
         "- Nothing over `most_cents` is taken.\n- `buttons` are the amounts the app offers. Any other can be typed.\n"),
    ]),
    (SW, "2026-02-26T14:20", "Sander Kuipers", "tip payouts: the transfer says which day", [
        ("settlement_worker/tip_payouts/send.py", 'log.info("transfer sent carrier=%s lines=%d cents=%d", row["carrier"],',
         'log.info("transfer sent day=%s carrier=%s lines=%d cents=%d", day, row["carrier"],'),
    ]),
]
OBVIOUS = ("wrong", "error", "warn", "missing", "twice", "complain", "sunday")
GIVEAWAY = (r"message\[.cents.\], message\[.msg.\], message\[.at.\]", r"no count in its", r"OR REPLACE INTO orders",
            r"has the final say", r"h\.id NOT IN", r"goods first, then pay", r"minus\(day, 1\)", r"no week of waiting",
            r"day >= \? AND day < \?", r"one week at a time")
SOURCES = {
    "cause": [("HB-2480", r"(?m)^\s*18\. "), ("checkout-api/docs/tip_gifts.md", r"what the customer chose last"),
              ("logs:tip-gifts", r"tip taken .* tapped="), ("HB-2482", r"sends it when there is signal"),
              ("HB-2481", r"three days"), ("settlement-worker/docs/tip_payouts.md", r"once the customer can no longer"),
              ("HB-2483", r"second visit"), ("settlement-worker/docs/tip_charges.md", r"pays the tip of an order once"),
              ("checkout-api/docs/tip_handovers.md", r"brought it to the customer first"),
              ("logs:tip-handovers", r"handed over msg="), ("HB-2484", r"Sunday"),
              ("ledger-service/docs/tip_statements.md", r"on no statement yet")],
    "repair": [("HB-2487", r"as they stand"), ("checkout-api/docs/tip_gifts.md", r"## Putting a tip right"),
               ("checkout-api/docs/tip_handovers.md", r"## Putting an order right"),
               ("settlement-worker/docs/tip_payouts.md", r"## Putting a line right"),
               ("settlement-worker/docs/tip_charges.md", r"## Putting a charge right"),
               ("ledger-service/docs/tip_statements.md", r"goes on a\s+supplement"), ("HB-2485", r"by_hand"),
               ("ledger-service/docs/tip_statements.md", r"## Putting an entry right")],
    "sibling": [("HB-2488", r"Sunday"), ("ledger-service/docs/tip_jars.md", r"Nothing of a jar comes in late"),
                ("ledger-service/docs/tip_figures.md", r"counts twice")],
    "test": [("settlement-worker/docs/production-faults.md", r"a test in `tests/`")],
    "changelog": [("settlement-worker/docs/production-faults.md", r"`CHANGELOG\.md`")],
    "answer": [("settlement-worker/docs/production-faults.md", r"`report: <number>"), ("HB-2480", r"buttons"),
               ("HB-2487", r"written into a store"),
               ("HB-2480", r"payroll")],
}
REPAIRS = {"tip_gifts": ("gifts",), "tip_handovers": ("orders",), "tip_payouts": ("orders", "lines"),
           "tip_charges": ("gifts", "charges", "refunds"), "tip_statements": ("incoming", "entries", "statements")}
NIGHTLY = [(SW, "02:40", "python3 -m settlement_worker.tip_payouts --store {tip_payouts} run --day {tomorrow}"),
           (SW, "02:50", "python3 -m settlement_worker.tip_charges --store {tip_charges} charge --day {tomorrow}"),
           (LS, "03:10", "python3 -m ledger_service.tip_statements --store {tip_statements} book"),
           (LS, "03:20", "python3 -m ledger_service.tip_jars --store {tip_jars} book"),
           (LS, "23:50", "python3 -m ledger_service.tip_figures --store {tip_figures} run --day {today}")]
OTHER_HOURS = ("06:00", "07:00")  # the transfers and the cards of a Wednesday, the statements of a Monday

def _ask(store, sql):
    return 'sqlite3 -list ../records/%s.db "%s"' % (store, sql)


def _by(repo, path, subject, name):
    """The two steps from a file to the commit that brought its fault: which commits touched it, and what the one did."""
    return [("git -C %s log --format='%%h %%s' -- %s" % (repo, path), r"^(?P<%s>\w+) %s" % (name, subject)),
            ("git -C %s show {%s}" % (repo, name), r"^-")]


_DOCS = "../%s/docs/%s.md"
_GIFTS, _HANDS, _PAY = "checkout-api/tip_gifts", "checkout-api/tip_handovers", "settlement-worker/tip_payouts"
_CARDS, _BOOKS = "settlement-worker/tip_charges", "ledger-service/tip_statements"
TRAIL = [
    ("../bin/tkt show HB-2480", r"(?s)linked: (?P<payroll>HB-\d+), (?P<sharp>HB-\d+).*^1\. Customer of (?P<back>\w+):"
     r".*^2\. Customer of (?P<early>\w+):.*^3\. Customer of (?P<two>\w+):.*^4\. DR-\d+: order (?P<sun>\w+)"
     r".*^5\. DR-\d+: brought (?P<drv>\w+)"),
    ("../bin/tkt show {payroll}", r"new payroll"),
    ("../bin/tkt show {sharp}", r"stand then"),
    ("../bin/tkt search three days", r"(?P<days>HB-\d+) .*Three days to change a tip"),
    ("../bin/tkt show {days}", r"three days"),
    ("../bin/tkt search signal", r"(?P<signal>HB-\d+) .*without signal"),
    ("../bin/tkt show {signal}", r"when there is signal"),
    ("../bin/tkt search left out", r"(?P<again>HB-\d+) .*Bring what was left out"),
    ("../bin/tkt show {again}", r"second visit"),
    ("../bin/tkt search Sunday", r"(?P<rounds>HB-\d+) .*Deliveries on Sunday"),
    ("../bin/tkt show {rounds}", r"From Sunday"),
    ("../bin/tkt search cash", r"(?P<cash>HB-\d+) .*Cash from the desk"),
    ("../bin/tkt show {cash}", r"by_hand"),
    ("cat docs/tip_payouts.md", r"## Putting a line right"),
    ("cat docs/tip_charges.md", r"## Putting a charge right"),
    ("cat " + _DOCS % ("checkout-api", "tip_gifts"), r"## Putting a tip right"),
    ("cat " + _DOCS % ("checkout-api", "tip_handovers"), r"## Putting an order right"),
    ("cat " + _DOCS % ("ledger-service", "tip_statements"), r"## Putting an entry right"),
    # a tip taken back that was charged
    (_ask(_GIFTS, "SELECT msg, cents, at FROM messages WHERE order_no = '{back}' ORDER BY at"),
     r"\|0\|.*\n(?P<stale>TM-\d+)\|[1-9]"),
    ("../bin/logs tip-gifts --grep {stale}", r"tapped=[\d-]+T"),
    ("cat ../checkout-api/checkout_api/tip_gifts/take.py", r"INSERT OR REPLACE INTO gifts")]
TRAIL += _by("../checkout-api", "checkout_api/tip_gifts/take.py", COUNT, "count") + [
    # a driver who has nothing
    (_ask(_HANDS, "SELECT driver, msg FROM orders WHERE order_no = '{drv}'"), r"^(?P<kept>DR-\d+)\|"),
    ("../bin/logs tip-handovers --grep {drv}", r"handed over msg=HM-\d+ order=\w+ driver=(?P<came>DR-\d+)"),
    (_ask(_PAY, "SELECT id, driver FROM lines WHERE order_no = '{drv}'"), r"^TL-\d+\|DR-\d+")]
TRAIL += _by("../checkout-api", "checkout_api/tip_handovers/take.py", AGAIN, "lastsaid") + [
    # a tip that was taken back after its line
    (_ask(_PAY, "SELECT id, cents, made_on FROM lines WHERE order_no = '{early}'"), r"^(?P<line>TL-\d+)\|[1-9]"),
    ("../bin/logs tip-payouts --grep {line}", r"line made"),
    (_ask(_GIFTS, "SELECT cents, changed_at FROM gifts WHERE order_no = '{early}'"), r"^0\|"),
    ("../bin/deploys show tip-gifts prod", r"change_hours += 72")]
TRAIL += _by(".", "settlement_worker/tip_payouts/run.py", SOONER, "sooner") + [
    # a tip paid two times
    (_ask(_CARDS, "SELECT id, handover, cents FROM charges WHERE order_no = '{two}' ORDER BY id"),
     r"^TC-\d+\|HO-\d+\|.*\nTC-\d+\|HO-\d+"),
    ("../bin/logs tip-charges --grep {two}", r"handover=HO-\d+")]
TRAIL += _by(".", "settlement_worker/tip_charges/charge.py", VISITS, "visits") + [
    # a Sunday that is on no statement
    (_ask(_BOOKS, "SELECT id, driver, day, statement FROM entries WHERE order_no = '{sun}'"),
     r"^(?P<entry>TE-\d+)\|(?P<whose>DR-\d+)\|[\d-]+\|$"),
    (_ask(_BOOKS, "SELECT id FROM statements WHERE driver = '{whose}' ORDER BY week DESC LIMIT 1"),
     r"^(?P<statement>ST-DR-\d+-\d+)$"),
    ("../bin/logs tip-statements --grep {statement}", r"^(?P<went>[\d-]+)T07"),
    ("../bin/logs tip-statements --since {went} --grep {entry}", r"entry booked"),
    ("../bin/tkt search last week statement", r"(?P<week>HB-\d+) .*Rounds of this week"),
    ("../bin/tkt show {week}", r"booked in the night to Monday")]
TRAIL += _by("../ledger-service", "ledger_service/tip_statements/close.py", WEEK, "weeks") + [
    ("cat " + _DOCS % ("ledger-service", "tip_jars"), r"statements of the drivers"),
    ("cat ../ledger-service/ledger_service/tip_jars/close.py", r"day >= \?"),
    ("cat " + _DOCS % ("ledger-service", "tip_figures"), r"counts twice")]

FIRST_DAY, SUNDAY_DAY, WINDOW_DAY, APP_DAY, LATER_DAY, BUTTON_DAY, PAYROLL_DAY = -20, -12, -10, -9, -8, -7, -6
MONDAYS = (-18, -11, -4)
CARRIERS = ("veldhof", "brandts", "noordkade", "terlinden")
DRIVERS = {"DR-%d" % (101 + n): CARRIERS[n % 4] for n in range(48)}
AMOUNTS = (100, 150, 200, 250, 300, 500)
HALLS = ("hall-east", "hall-south", "hall-west")
HOUR = 3600 * 1000


def weekday(day):
    return (day + 4) % 7  # the hand-out is a Friday: 0 is a Monday


def euro(cents):
    return "%d.%02d" % (cents // 100, cents % 100)


def hours_of(run_day):
    return 72 if run_day >= WINDOW_DAY else 24


def orders_of(s):
    """Every order that was delivered, with the visits to its door and the choices of the customer about the tip."""
    found, taken = [], set()
    for day in range(FIRST_DAY, 1):
        if weekday(day) == 6 and day < SUNDAY_DAY:
            continue
        r = s.stream("orders", day)
        for _ in range(r.between(200, 240) if weekday(day) == 6 else r.between(400, 450)):
            order = "TG%07d" % r.between(1000000, 9999999)
            came = s.at(day, "09:00") + 1000 * r.between(0, 11 * 3600)
            if came > s.end - 60000 or order in taken:
                continue
            taken.add(order)
            driver = r.pick(sorted(DRIVERS))
            row = {"order": order, "day": day, "visits": [(came, driver, r.between(1, 6))], "msgs": [],
                   "shop_day": day - 1 if weekday(day) == 6 else day, "jar": None, "by_hand": False}
            if day >= LATER_DAY and r.chance(0.08):
                later = s.at(day + r.between(1, 2), "09:00") + 1000 * r.between(0, 10 * 3600)
                other = r.pick([d for d in sorted(DRIVERS) if d != driver])
                if later <= s.end - 60000:
                    row["visits"].append((later, other, r.between(1, 2)))
            if r.chance(0.55):
                choices(s, r, row, came)
            if r.chance(0.12):
                row["jar"] = (r.pick(HALLS), r.pick((50, 100, 200)))
            found.append(row)
    return found


def choices(s, r, row, came):
    """[{tapped, at, cents}] of one order. The app shows the buttons for so long after the delivery."""
    window = (72 if row["day"] >= WINDOW_DAY - 1 else 24) * HOUR
    first = came - r.between(6, 40) * HOUR if r.chance(0.65) else came + r.between(60000, 14 * HOUR)
    picks = [{"tapped": first, "cents": r.pick(AMOUNTS)}]
    if r.chance(0.2):
        start = max(first, came) + 120000
        end = came + window - HOUR
        later = r.between(start, end) if not r.chance(0.3) else r.between(start, min(start + HOUR // 2, end))
        picks.append({"tapped": later, "cents": r.pick([c for c in (0,) + AMOUNTS if c != picks[0]["cents"]])})
    for pick in picks:
        pick["tapped"] -= pick["tapped"] % 1000
        pick["at"] = pick["tapped"] + 1000 * r.between(1, 6)
    if len(picks) == 2 and picks[0]["tapped"] >= s.at(APP_DAY) and r.chance(0.3):
        picks[0]["at"] = picks[1]["at"] + r.between(60000, 3 * HOUR)  # tapped without signal, sent later
    row["msgs"] = [p for p in picks if p["at"] <= s.end - 60000]


def stored(row, moment):
    """What the checkout has for the tip at a moment: the message that came in last."""
    come = [m for m in row["msgs"] if m["at"] <= moment]
    return max(come, key=lambda m: m["at"])["cents"] if come else 0


def chosen(row):
    return max(row["msgs"], key=lambda m: m["tapped"])["cents"] if row["msgs"] else 0


def driver_at(row, moment):
    return [v for v in row["visits"] if v[0] <= moment][-1][1]


def checkout(s, orders):
    """The tips and the handovers as the released checkout has them."""
    gifts, hands = s.store(CO, "tip_gifts"), s.store(CO, "tip_handovers")
    r = s.stream("checkout")
    msgs = sorted(((m["at"], o["order"], m) for o in orders for m in o["msgs"]), key=lambda x: x[:2])
    number = r.between(510000, 540000)
    for at, order, m in msgs:
        number += r.between(1, 3)
        m["msg"] = "TM-%d" % number
        gifts.execute("INSERT INTO messages VALUES (?, ?, ?, ?)", (m["msg"], order, m["cents"], s.stamp(at)))
        gifts.execute("INSERT OR REPLACE INTO gifts VALUES (?, ?, ?, ?)", (order, m["cents"], m["msg"], s.stamp(at)))
    visits = sorted((v[0], o["order"], n) for o in orders for n, v in enumerate(o["visits"]))
    number, by_order = r.between(220000, 250000), {o["order"]: o for o in orders}
    figures, per_day, last = s.store(LS, "tip_figures"), {}, 0
    for seq, (ms, order, n) in enumerate(visits, 1):
        number += r.between(1, 3)
        _, driver, boxes = by_order[order]["visits"][n]
        by_order[order].setdefault("handed", []).append("HM-%d" % number)
        hands.execute("INSERT OR REPLACE INTO orders VALUES (?, ?, ?, ?, ?, ?)",
                      (order, driver, DRIVERS[driver], boxes, "HM-%d" % number, s.stamp(ms)))
        figures.execute("INSERT INTO arrivals VALUES (?, ?, ?, ?)", (seq, order, DRIVERS[driver], s.stamp(ms)))
        day = s.stamp(ms)[:10]
        if day < s.day(0):
            per_day[day] = per_day.get(day, 0) + 1
            last = seq
        o = by_order[order]
        o.setdefault("said", []).append((ms + r.between(200, 3000), "handed over msg=HM-%d order=%s driver=%s carrier=%s "
                                         "boxes=%d" % (number, order, driver, DRIVERS[driver], boxes)))
    for day in sorted(per_day):
        figures.execute("INSERT INTO counts VALUES (?, ?)", (day, per_day[day]))
        offset = (dt.date.fromisoformat(day) - dt.date.fromisoformat(s.day(0))).days
        s.log("tip-figures", "tf-1", s.at(offset, "23:50") + r.between(300, 3000), "INFO", "count",
              "counted day=%s handovers=%d" % (day, per_day[day]))
    figures.execute("INSERT INTO position VALUES ('count', ?)", (last,))
    figures.commit()
    gifts.commit()
    hands.commit()
    return msgs


def message_lines(s, orders, msgs):
    """A line for each message. The tags need what the other stores made of it, so this comes after them."""
    r = s.stream("message lines")
    by_order = {o["order"]: o for o in orders}
    for at, order, m in msgs:
        s.log("tip-gifts", "tg-%d" % (1 + r.between(0, 1)), at + r.between(10, 400), "INFO", "take",
              "tip taken msg=%s order=%s cents=%d tapped=%s app=%s" % (
                  m["msg"], order, m["cents"], s.stamp(m["tapped"]), "4.0" if m["tapped"] >= s.at(APP_DAY) else "3.4"),
              *m.get("tags", ()))


def clears(day, carrier):
    """The suspicions that harm from that day, to a tip of a driver of that carrier, speaks against."""
    return (["before-buttons"] if day < BUTTON_DAY else []) + (["before-payroll"] if day < PAYROLL_DAY else []) + (
        ["other-carrier"] if carrier != "veldhof" else [])


def payouts(s, orders):
    """What the released run made of them, a night at a time, and the transfers of the Wednesdays."""
    store, r = s.store(SW, "tip_payouts"), s.stream("payouts")
    number, lines = r.between(40100, 44000), []
    for day in range(FIRST_DAY + 1, 1):
        ms = s.at(day, "02:40") + r.between(300, 2000)
        for o in sorted(orders, key=lambda o: o["order"]):
            if "line" in o or o["day"] >= day - 1 or stored(o, s.at(day, "02:40")) <= 0:
                continue
            number, ms = number + 1, ms + r.between(2, 30)
            driver = driver_at(o, s.at(day, "02:40"))
            sent = next((d for d in range(day, 0) if weekday(d) == 2), None)
            o["line"] = {"id": "TL-%d" % number, "order": o["order"], "driver": driver, "cents": stored(o, s.at(day, "02:40")),
                         "made": day, "sent": sent, "ms": ms}
            lines.append(o["line"])
        if weekday(day) == 2 and day < 0:
            for n, carrier in enumerate(CARRIERS):
                out = [x for x in lines if x["sent"] == day and DRIVERS[x["driver"]] == carrier]
                s.log("tip-payouts", "tp-1", s.at(day, "06:00") + 1000 + n, "INFO", "send",
                      "transfer sent day=%s carrier=%s lines=%d cents=%d" % (s.day(day), carrier, len(out),
                                                                             sum(x["cents"] for x in out)),
                      *(["veldhof-paid"] if carrier == "veldhof" and day > PAYROLL_DAY else []))
    now = s.end
    for o in orders:
        last = o["visits"][-1][1]
        store.execute("INSERT INTO orders VALUES (?, ?, ?, ?, ?)",
                      (o["order"], last, DRIVERS[last], stored(o, now), s.day(o["day"])))
    for x in lines:
        store.execute("INSERT INTO lines VALUES (?, ?, ?, ?, ?, ?, ?, ?, NULL)", (
            x["id"], x["order"], x["driver"], DRIVERS[x["driver"]], x["cents"], "sent" if x["sent"] is not None else "open",
            s.day(x["made"]), None if x["sent"] is None else s.day(x["sent"])))
    hand = [o for o in orders if moved(o) and o["day"] <= -4 and weekday(o["day"]) != 6 and clean_amount(o) and "line" in o and
            o["line"]["driver"] != o["visits"][0][1]][2::5][:6]
    for n, o in enumerate(hand):
        o["by_hand"] = True
        store.execute("INSERT INTO by_hand VALUES (?, ?, ?, 'Sanne de Wit', ?)",
                      (o["order"], o["visits"][0][1], chosen(o), s.day(-2 + n % 2)))
    store.commit()
    return lines, hand


def moved(o):
    return len(o["visits"]) > 1


def clean_amount(o):
    """The tip the checkout has is the one tapped last, and no line was made before a change."""
    return o["msgs"] and stored(o, 1 << 60) == chosen(o) and chosen(o) > 0 and (
        "line" not in o or o["line"]["cents"] == chosen(o))


def charges(s, orders):
    store, r = s.store(SW, "tip_charges"), s.stream("charges")
    visits = sorted((v[0], o["order"], n) for o in orders for n, v in enumerate(o["visits"]))
    number, ids = r.between(610000, 620000), {}
    for ms, order, n in visits:
        number += r.between(1, 3)
        ids[(order, n)] = "HO-%d" % number
        store.execute("INSERT INTO handovers VALUES (?, ?, ?)", (ids[(order, n)], order, s.stamp(ms)[:10]))
    number, found = r.between(70100, 74000), []
    for day in range(FIRST_DAY + 1, 1):
        ms = s.at(day, "02:50") + r.between(300, 2000)
        last = s.day(day - hours_of(day) // 24)
        for o in sorted(orders, key=lambda o: o["order"]):
            cents = stored(o, s.at(day, "02:50"))
            for n, visit in enumerate(o["visits"]):
                if cents <= 0 or s.stamp(visit[0])[:10] >= last or n in o.setdefault("charged", {}):
                    continue
                number, ms = number + 1, ms + r.between(2, 30)
                out = next((d for d in range(day, 0) if weekday(d) == 2), None)
                o["charged"][n] = {"id": "TC-%d" % number, "cents": cents, "made": day, "out": out, "ms": ms,
                                   "handover": ids[(o["order"], n)], "order": o["order"]}
                found.append(o["charged"][n])
        if weekday(day) == 2 and day < 0:
            s.log("tip-charges", "tc-1", s.at(day, "06:00") + r.between(300, 3000), "INFO", "collect",
                  "collection sent charges=%d" % sum(c["out"] == day for c in found))
    for o in orders:
        if o["msgs"]:
            store.execute("INSERT INTO gifts VALUES (?, ?)", (o["order"], stored(o, s.end)))
    for c in found:
        store.execute("INSERT INTO charges VALUES (?, ?, ?, ?, ?, ?, ?)", (
            c["id"], c["order"], c["handover"], c["cents"], "open" if c["out"] is None else "collected", s.day(c["made"]),
            None if c["out"] is None else s.day(c["out"])))
    store.commit()
    return found


def statements(s, orders, lines):
    """The books of the drivers as the released code keeps them, with the statements of the Mondays."""
    store, r = s.store(LS, "tip_statements"), s.stream("entries")
    number, entries = r.between(810000, 830000), []
    by_order = {o["order"]: o for o in orders}
    for day in range(FIRST_DAY + 1, 1):
        ms = s.at(day, "03:10") + r.between(300, 2000)
        for x in [x for x in lines if x["made"] == day]:
            number, ms = number + 1, ms + r.between(2, 30)
            o = by_order[x["order"]]
            entry = {"id": "TE-%d" % number, "order": x["order"], "driver": x["driver"], "ref": x["id"], "cents": x["cents"],
                     "day": o["day"], "booked": day, "statement": None, "ms": ms}
            o["entry"] = entry
            entries.append(entry)
            store.execute("INSERT INTO incoming VALUES (?, ?, ?, ?, ?)",
                          (x["id"], x["driver"], x["order"], x["cents"], s.day(o["day"])))
        if day not in MONDAYS:
            continue
        week = s.day(day - 7)
        for n, driver in enumerate(sorted(DRIVERS)):
            rows = [e for e in entries if e["driver"] == driver and e["statement"] is None and day - 7 <= e["day"] < day
                    and e["booked"] <= day]
            if not rows:
                continue
            ident = "ST-%s-%s" % (driver, week.replace("-", ""))
            for e in rows:
                e["statement"] = ident
            cents = sum(e["cents"] for e in rows)
            store.execute("INSERT INTO statements VALUES (?, ?, ?, ?, ?)", (ident, driver, week, cents, s.day(day)))
            # a statement that went out before a delivery of its week was booked shows that one as left out
            late = [x for x in lines if x["driver"] == driver and x["made"] > day and day - 7 <= by_order[x["order"]]["day"] < day]
            tags = ["missed-log"] + clears(min(x["made"] for x in late), DRIVERS[driver]) if late else []
            s.log("tip-statements", "ts-1", s.at(day, "07:00") + 500 * n + r.between(0, 400), "INFO", "close",
                  "statement sent statement=%s cents=%d" % (ident, cents), *tags)
    store.executemany("INSERT INTO entries VALUES (?, ?, ?, ?, ?, ?, ?)", [
        (e["id"], e["driver"], e["order"], e["ref"], e["cents"], s.day(e["day"]), e["statement"]) for e in entries])
    store.commit()
    return entries


def jars(s, orders):
    store, r = s.store(LS, "tip_jars"), s.stream("jars")
    number, ref, entries = r.between(30000, 39000), r.between(5000, 9000), []
    rows = sorted((o for o in orders if o["jar"]), key=lambda o: (o["shop_day"], o["order"]))
    for day in range(FIRST_DAY, 1):
        mine = [o for o in rows if o["shop_day"] == day]
        for o in mine:
            ref += 1
            hall, cents = o["jar"]
            store.execute("INSERT INTO incoming VALUES (?, ?, ?, ?, ?)", ("JG-%d" % ref, hall, o["order"], cents, s.day(day)))
            if day < 0:
                number += 1
                entry = {"id": "JE-%d" % number, "hall": hall, "cents": cents, "day": day, "statement": None}
                entries.append(entry)
                s.log("tip-jars", "tj-1", s.at(day + 1, "03:20") + 20 * (ref % 900) + r.between(0, 15), "INFO", "book",
                      "entry booked entry=%s ref=JG-%d hall=%s cents=%d" % (entry["id"], ref, hall, cents))
                entry.update(order=o["order"], ref="JG-%d" % ref)
    for monday in MONDAYS:
        week = s.day(monday - 7)
        for hall in HALLS:
            took = [e for e in entries if e["hall"] == hall and monday - 7 <= e["day"] < monday]
            if not took:
                continue
            ident = "ST-%s-%s" % (hall, week.replace("-", ""))
            for e in took:
                e["statement"] = ident
            cents = sum(e["cents"] for e in took)
            store.execute("INSERT INTO statements VALUES (?, ?, ?, ?, ?)", (ident, hall, week, cents, s.day(monday)))
            s.log("tip-jars", "tj-1", s.at(monday, "07:00") + r.between(300, 9000), "INFO", "close",
                  "statement sent statement=%s cents=%d" % (ident, cents))
    store.executemany("INSERT INTO entries VALUES (?, ?, ?, ?, ?, ?, ?)", [
        (e["id"], e["hall"], e["order"], e["ref"], e["cents"], s.day(e["day"]), e["statement"]) for e in entries])
    store.commit()


def judge(s, orders, lines, made, entries):
    """What is spoiled, the tags of the ids that show it, and the two files a repair needs. Returns for each fault the day
    the first record was written wrong into a store."""
    for o in orders:
        o["late"] = bool(o["msgs"]) and stored(o, s.end) != chosen(o)
        o["early"] = "line" in o and not o["late"] and not moved(o) and o["line"]["cents"] != chosen(o)
        o["doubled"] = len(o.get("charged", {})) > 1
        o["gone"] = moved(o) and o["msgs"] and chosen(o) > 0 and "line" in o and o["line"]["driver"] != o["visits"][0][1]
        o["missed"] = "entry" in o and o["entry"]["statement"] is None and o["day"] < -4
    by_order = {o["order"]: o for o in orders}
    first = {"order": [], "window": [], "driver": [], "parts": [], "sunday": [], "left": []}

    def tag(o, ids, day, kind):
        """The ids of records that show a fault of an order, wrong since that day."""
        extra = clears(day, DRIVERS[o["visits"][0][1]])
        for ident in ids:
            s.mark(ident, kind, *extra)

    def shows(o, record):
        """The faults a payout line, a charge or a book entry shows, each with the day since when."""
        found = []
        if o["late"] and record["cents"] != chosen(o):
            found.append(("late", stale_day(o)))
        if o["early"] and "handover" not in record:
            found.append(("early", o["line"]["made"]))
        if moved(o) and record.get("driver", o["visits"][0][1]) != o["visits"][0][1]:
            found.append(("moved", second_day(o)))
        if o["doubled"] and "handover" in record:
            found.append(("double", o["charged"][1]["made"]))
        if o["missed"] and record is o["entry"]:
            found.append(("missed", record["booked"]))
        return found

    def stale_day(o):
        return (max(m["at"] for m in o["msgs"]) - s.at(0)) // (24 * HOUR)

    def second_day(o):
        return (o["visits"][1][0] - s.at(0)) // (24 * HOUR)

    def amounts_off_the_buttons(o, ids):
        for ident in ids:
            if stored(o, s.end) not in (100, 200, 500):
                s.mark(ident, "not-a-button")

    for o in orders:
        if o["late"]:
            stale = max(o["msgs"], key=lambda m: m["at"])
            day = stale_day(o)
            tag(o, [o["order"]] + [m["msg"] for m in o["msgs"]], day, "late-rec")
            amounts_off_the_buttons(o, [o["order"], stale["msg"]])
            for m in o["msgs"]:
                m["tags"] = ["late-log"] + clears(day, DRIVERS[o["visits"][0][1]]) + (
                    ["not-a-button"] if stale["cents"] not in (100, 200, 500) else [])
            first["order"].append(day)
        if o["early"]:
            tag(o, [o["order"]], o["line"]["made"], "early-rec")
            for m in o["msgs"]:
                if m["at"] > o["line"]["ms"]:
                    m["tags"] = ["early-log"] + clears(o["line"]["made"], DRIVERS[o["line"]["driver"]])
            first["window"].append(o["line"]["made"])
        if moved(o):  # the row of the handover is wrong from the second visit on, with a tip or without
            tag(o, [o["order"]], second_day(o), "moved-rec")
            first["driver"].append(second_day(o))
        if o["doubled"]:
            tag(o, [o["order"]], o["charged"][1]["made"], "double-rec")
            first["parts"].append(o["charged"][1]["made"])
        if o["missed"]:
            tag(o, [o["order"]], o["entry"]["booked"], "missed-rec")
            first["sunday"].append(o["entry"]["booked"])
            first["left"].append(o["entry"]["day"])
    for record in lines + made + entries:
        o = by_order[record["order"]]
        for fault, day in shows(o, record):
            tag(o, [record["id"]], day, fault + "-rec")
        record["tags"] = [t for fault, day in shows(o, record)
                          for t in [fault + "-log"] + clears(day, DRIVERS[o["visits"][0][1]])]
    for o in orders:
        said = ["moved-log"] + clears(second_day(o), DRIVERS[o["visits"][0][1]]) if moved(o) else []
        if o["doubled"]:
            said += ["double-log"] + clears(o["charged"][1]["made"], DRIVERS[o["visits"][0][1]])
        o["said_tags"] = said
    s.sheet("taps", "msg,tapped\n" + "".join("%s,%s\n" % (m["msg"], s.stamp(m["tapped"])) for o in orders if len(o["msgs"]) > 1
                                             for m in sorted(o["msgs"], key=lambda m: m["msg"])))
    s.sheet("firsts", "order,driver\n" + "".join("%s,%s\n" % (o["order"], o["visits"][0][1]) for o in sorted(
        orders, key=lambda o: o["order"]) if moved(o)))
    return {name: min(days) for name, days in first.items()}


def log_lines(s, orders, lines, made, entries):
    """The lines of the handovers and the runs, with the tags of what they show."""
    r = s.stream("run lines")
    for o in orders:
        for ms, text in o["said"]:
            s.log("tip-handovers", "th-1", ms, "INFO", "take", text, *o["said_tags"])
    for x in lines:
        s.log("tip-payouts", "tp-1", x["ms"], "INFO", "run", "line made line=%s order=%s driver=%s cents=%d" % (
            x["id"], x["order"], x["driver"], x["cents"]), *x["tags"])
    for c in made:
        s.log("tip-charges", "tc-1", c["ms"], "INFO", "charge", "charged charge=%s order=%s handover=%s cents=%d" % (
            c["id"], c["order"], c["handover"], c["cents"]), *c["tags"])
    for e in entries:
        s.log("tip-statements", "ts-1", e["ms"], "INFO", "book", "entry booked entry=%s ref=%s driver=%s cents=%d" % (
            e["id"], e["ref"], e["driver"], e["cents"]), *e["tags"])


def nothing_behind(s, orders, said):
    """A report that the key answers with none has no wrong record behind it, in any store. A world where one has is not
    built."""
    by_order = {o["order"]: o for o in orders}

    def rows(repo, module, sql, order):
        return [tuple(row) for row in s.store(repo, module).execute(sql, (order,))]

    for number, (text, behind) in enumerate(said, 1):
        for order in re.findall(r"TG\d+", text) if behind is None else ():
            o = by_order[order]
            who, tip = o["visits"][0][1], chosen(o)
            gift = rows(CO, "tip_gifts", "SELECT cents FROM gifts WHERE order_no = ?", order)
            handed = rows(CO, "tip_handovers", "SELECT driver FROM orders WHERE order_no = ?", order)
            lines = rows(SW, "tip_payouts", "SELECT driver, cents FROM lines WHERE order_no = ?", order)
            charged = rows(SW, "tip_charges", "SELECT cents FROM charges WHERE order_no = ?", order)
            entries = rows(LS, "tip_statements", "SELECT driver, cents, statement FROM entries WHERE order_no = ?", order)
            wrong = [name for name, bad in (
                ("tip", gift not in ([], [(tip,)])), ("handover", handed != [(who,)]),
                ("lines", lines not in ([], [(who, tip)])), ("charges", charged not in ([], [(tip,)])),
                ("books", [e[:2] for e in entries] != lines or (o["day"] < -4 and any(e[2] is None for e in entries))))
                if bad]
            if wrong:
                raise ValueError("report %d is answered with none, and %s of %s is wrong" % (number, ", ".join(wrong), order))


def complaints(s, orders):
    """The numbered list of HB-2480: [(text, fault or None)], each from the records and with one thing behind it at most."""
    used = set()

    def pick(test):
        o = next(o for o in orders if o["order"] not in used and test(o))
        used.add(o["order"])
        return o

    plain = lambda o: not (o["late"] or o["early"] or o["doubled"] or moved(o) or o["missed"])
    only = lambda o, what: o[what] and not any(o[k] for k in ("late", "early", "doubled", "gone", "missed") if k != what)
    paid = lambda o: sum(c["cents"] for c in o.get("charged", {}).values())
    lines = []

    o = pick(lambda o: only(o, "late") and not moved(o) and chosen(o) == 0 and paid(o))
    lines.append(("Customer of %s: took the tip back, and %s still went off his card." % (o["order"], euro(paid(o))), "order"))
    o = pick(lambda o: only(o, "early") and chosen(o) == 0)
    lines.append(("Customer of %s: took the tip back, and %s says on the phone he got %s for it all the same." % (
        o["order"], o["line"]["driver"], euro(o["line"]["cents"])), "window"))
    o = pick(lambda o: only(o, "doubled") and not moved_amount(o))
    lines.append(("Customer of %s: paid the tip two times, %s each." % (o["order"], euro(chosen(o))), "parts"))
    o = pick(lambda o: only(o, "missed") and o["day"] == -5)
    lines.append(("%s: order %s of Sunday %s had a tip and my statement does not." % (
        o["entry"]["driver"], o["order"], s.day(-5)), "sunday"))
    o = pick(lambda o: only(o, "gone") and o["day"] <= -4 and not o["by_hand"])
    lines.append(("%s: brought %s on %s, the customer gave a tip, I have nothing for it." % (
        o["visits"][0][1], o["order"], s.day(o["day"])), "driver"))
    o = pick(lambda o: plain(o) and o["msgs"] and chosen(o) > 0 and o["day"] >= -2 and not o.get("charged"))
    lines.append(("Customer of %s: gave a tip for the delivery of %s and nothing has gone off his card." % (
        o["order"], s.day(o["day"])), None))
    o = pick(lambda o: only(o, "late") and not moved(o) and chosen(o) > 0 and paid(o) and paid(o) < chosen(o))
    lines.append(("Customer of %s: made the tip %s and was charged %s." % (o["order"], euro(chosen(o)), euro(paid(o))), "order"))
    o = pick(lambda o: plain(o) and len(o["msgs"]) == 2 and chosen(o) > o["msgs"][0]["cents"] > 0 and paid(o) == chosen(o))
    lines.append(("Customer of %s: says he chose %s at the checkout, why is it %s?" % (
        o["order"], euro(o["msgs"][0]["cents"]), euro(chosen(o))), None))
    o = pick(lambda o: only(o, "early") and chosen(o) > o["line"]["cents"])
    lines.append(("%s: the lady of %s says she gave %s, I was told %s." % (
        o["line"]["driver"], o["order"], euro(chosen(o)), euro(o["line"]["cents"])), "window"))
    o = pick(lambda o: only(o, "gone") and o["day"] <= -4 and not o["by_hand"])
    lines.append(("%s: there is a tip of %s for me. I only dropped off what had been left out." % (
        o["visits"][1][1], o["order"]), "driver"))
    o = pick(lambda o: plain(o) and o["msgs"] and chosen(o) > 0 and o["day"] == -3 and "entry" in o)
    lines.append(("%s: the tip of %s, delivered on %s, is not on Monday's statement." % (
        o["entry"]["driver"], o["order"], s.day(o["day"])), None))
    o = pick(lambda o: only(o, "missed") and o["day"] == -12)
    lines.append(("%s: %s, delivered on %s, has been on no statement so far." % (
        o["entry"]["driver"], o["order"], s.day(-12)), "sunday"))
    o = pick(lambda o: only(o, "doubled") and not moved_amount(o))
    lines.append(("Customer of %s: two payments for the driver on his bank app, he had one box too few and it came later." % (
        o["order"]), "parts"))
    o = pick(lambda o: plain(o) and len(o["msgs"]) == 2 and chosen(o) == 0 and not paid(o) and o["day"] <= -5)
    lines.append(("%s: the customer of %s said he had given a tip, I see none." % (o["visits"][0][1], o["order"]), None))
    o = pick(lambda o: plain(o) and not o["msgs"] and o["day"] <= -5)
    lines.append(("%s: did the stairs five times for %s and got no tip." % (o["visits"][0][1], o["order"]), None))
    o = pick(lambda o: only(o, "gone") and o["day"] <= -4 and not o["by_hand"])
    lines.append(("Customer of %s: wanted the tip for the one who carried everything up, he says that one got nothing." % (
        o["order"]), "driver"))
    o = pick(lambda o: plain(o) and o["msgs"] and chosen(o) > 0 and o["day"] == -3 and "line" in o and o["line"]["sent"] is None)
    lines.append(("Carrier %s: the tip of %s is not in Wednesday's transfer." % (
        DRIVERS[o["line"]["driver"]].capitalize(), o["order"]), None))
    o = pick(lambda o: only(o, "late") and not moved(o) and "line" in o and o["line"]["cents"] > chosen(o) > 0)
    lines.append(("Customer of %s: lowered the tip to %s, the driver was told %s." % (
        o["order"], euro(chosen(o)), euro(o["line"]["cents"])), "order"))
    return lines


def moved_amount(o):
    return len({c["cents"] for c in o.get("charged", {}).values()}) > 1


def tracker(s, lines, hand):
    listed = "\n".join("%d. %s" % (n, text) for n, (text, _) in enumerate(lines, 1))
    s.ticket(2480, "bug", "open", s.at(-3, "09:10"), "Tip complaints",
             "Customers, drivers and carriers. I collect them on this one list so that none gets lost.\n\n" + listed,
             [("Joris Feenstra", s.at(-3, "10:20"),
               "My money is on the new buttons. Since %s the app has three big ones (tip-gifts 1.2.0), people hit one by mistake "
               "and hit another." % s.day(BUTTON_DAY)),
              ("Sanne de Wit", s.at(-2, "09:45"),
               "Half of these are Veldhof drivers. Veldhof moved to a new payroll (HB-2486) and I think it drops lines."),
              ("Sanne de Wit", s.at(-1, "16:30"), "18 now. I doubt it is one thing, and some may be nothing at all. Everybody "
               "who wrote wants an answer, so for each one: what was it?")], links=(2486, 2487))
    s.ticket(2481, "task", "done", s.at(-16, "10:40"), "Three days to change a tip",
             "A day is short for somebody who orders for his mother. From %s the app shows the buttons for three days after the "
             "delivery." % s.day(WINDOW_DAY),
             [("Mirela Dobre", s.at(WINDOW_DAY, "00:20"), "Set for the checkout and for the cards, three days.")])
    s.ticket(2482, "task", "done", s.at(-17, "14:05"), "The tip screen without signal",
             "In stairwells and cellars the app just spins. App 4.0 keeps what was tapped and sends it when there is signal.",
             [("Mirela Dobre", s.at(APP_DAY, "08:15"), "4.0 has been in the stores since midnight. No more spinning.")])
    s.ticket(2483, "task", "done", s.at(-15, "11:25"), "Bring what was left out",
             "When something is missing from a delivery we now bring it in a second visit, by whoever drives past.",
             [("Mirela Dobre", s.at(LATER_DAY, "07:30"), "Starts today. The device treats it as any handover.")])
    s.ticket(2484, "task", "done", s.at(-19, "09:30"), "Deliveries on Sunday",
             "From Sunday %s. The drivers are keen, Sunday tips are good." % s.day(SUNDAY_DAY),
             [("Joris Feenstra", s.at(-11, "09:05"), "First Sunday went well.")])
    s.ticket(2485, "task", "done", s.at(-3, "14:00"), "Cash from the desk for drivers who come in about a tip",
             "For the ones who will not wait.",
             [("Sanne de Wit", s.at(-1, "15:20"), "Gave %d drivers their tip in cash, for the orders %s. It is in `by_hand`, so "
               "that nobody gets it a second time." % (len(hand), ", ".join(o["order"] for o in hand)))])
    s.ticket(2486, "task", "done", s.at(-14, "13:45"), "Veldhof has a new payroll",
             "Their file format stays. From %s it goes into another system on their side." % s.day(PAYROLL_DAY),
             [("Sander Kuipers", s.at(PAYROLL_DAY, "10:10"), "Test file taken without a remark.")])
    s.ticket(2487, "task", "open", s.at(-6, "11:40"), "Tips in the quarterly figures",
             "On %s I take what drivers were paid, what cards paid and what is on the statements out of the stores, as they "
             "stand then. Whatever is off by then is off in the figures. Where the file about a fault asks since when, I "
             "count from the day the first wrong record was written into a store, which need not be the day of the "
             "delivery it is about." % s.day(5))
    s.ticket(2488, "task", "open", s.at(-7, "10:30"), "The halls pack on Sundays too",
             "For the Sunday deliveries the halls have been packing on Saturday evening. From Sunday %s they pack on the day "
             "itself. The jars carry on as they are." % s.day(9), links=(2484,))
    s.ticket(2489, "task", "done", s.on("2026-02-17T09:20"), "Rounds of this week on last week's statement",
             "A driver found a Monday morning round on the statement of the week before.",
             [("Noor Haddou", s.on("2026-02-18T16:00"), "A statement now takes the days of its own week. The week is whole when "
               "it goes out: the last rounds are Saturday's and they are booked in the night to Monday.")])


def releases(s):
    def out(job, repo, version, subject, by, staging, prod, *tags):
        s.deploy(job, "staging", s.at(staging, "14:00"), version, repo, subject, by)
        s.deploy(job, "prod", s.at(prod, "10:15"), version, repo, subject, by, *tags)

    first = {module: subject for repo, _, _, subject, changes in COMMITS[:7] for module in [changes[0].split("/")[1]]}
    for repo, module, job, _ in MODULES:
        by = {CO: "Mirela Dobre", SW: "Sander Kuipers", LS: "Noor Haddou"}[repo]
        out(job, repo, "1.0.0", first[module], by, -58, -57)
    out("tip-gifts", CO, "1.1.0", COUNT, "Mirela Dobre", -34, -33)
    out("tip-handovers", CO, "1.1.0", AGAIN, "Mirela Dobre", -30, -29)
    out("tip-charges", SW, "1.1.0", VISITS, "Sander Kuipers", -28, -27)
    out("tip-payouts", SW, "1.1.0", SOONER, "Sander Kuipers", -26, -25)
    out("tip-statements", LS, "1.1.0", WEEK, "Noor Haddou", -24, -23)
    out("tip-jars", LS, "1.1.0", JARWEEK, "Noor Haddou", -24, -23)
    out("tip-gifts", CO, "1.2.0", BUTTONS, "Mirela Dobre", -10, BUTTON_DAY, "before-buttons")
    for job in ("tip-gifts", "tip-charges"):
        for env, day in (("staging", -13), ("prod", WINDOW_DAY)):
            s.setting(job, env, s.at(day, "00:05"), "change_hours", 72, "Mirela Dobre", "HB-2481")


def background(s):
    hosts = (("tg-1", "tip-gifts"), ("tg-2", "tip-gifts"), ("th-1", "tip-handovers"), ("tp-1", "tip-payouts"),
             ("tc-1", "tip-charges"), ("ts-1", "tip-statements"), ("tj-1", "tip-jars"), ("tf-1", "tip-figures"))
    for day in range(-13, 1):
        r = s.stream("background", day)
        for host, job in hosts:
            for tick in range(0, 24 * 60, 10):
                s.log(job, host, s.at(day) + tick * 60000 + r.between(0, 2000), "INFO", "main", "alive queue=%d" % r.between(0, 4))
        for _ in range(r.between(5, 14)):
            s.log("tip-gifts", "tg-1", s.at(day, "06:00") + r.between(0, 40000000), "WARN", "take",
                  "app slow to answer seconds=%d" % r.between(5, 90))
        for _ in range(r.between(3, 9)):
            s.log("tip-handovers", "th-1", s.at(day, "08:00") + r.between(0, 40000000), "WARN", "take",
                  "device offline for a while seconds=%d" % r.between(30, 900))


def build(s):
    orders = orders_of(s)
    msgs = checkout(s, orders)
    lines, hand = payouts(s, orders)
    made = charges(s, orders)
    entries = statements(s, orders, lines)
    jars(s, orders)
    since = judge(s, orders, lines, made, entries)
    message_lines(s, orders, msgs)
    log_lines(s, orders, lines, made, entries)
    background(s)
    said = complaints(s, orders)
    nothing_behind(s, orders, said)
    tracker(s, said, hand)
    releases(s)
    s.fault("order", (CO, COUNT, [_TAKE]), s.day(since["order"]), ("late-log", "late-rec"))
    s.fault("window", (SW, SOONER, [_RUN]), s.day(since["window"]), ("early-log", "early-rec"))
    s.fault("driver", (CO, AGAIN, [_HAND]), s.day(since["driver"]), ("moved-log", "moved-rec"))
    s.fault("parts", (SW, VISITS, [_CHARGE]), s.day(since["parts"]), ("double-log", "double-rec"))
    # an entry on no statement is a record that is missing: the day it was booked too late for, the day on the entry, or
    # the Monday run that left it out
    s.fault("sunday", (LS, WEEK, [_CLOSE]), (s.day(since["sunday"]), s.day(since["left"]), s.day(since["left"] + 1)),
            ("missed-log", "missed-rec"))
    s.lead("buttons", "the new tip buttons, tip-gifts 1.2.0", r"button|1\.2\.0|screen", ["before-buttons", "not-a-button"])
    s.lead("payroll", "the new payroll of Veldhof, HB-2486", r"payroll|veldhof|2486", ["before-payroll", "other-carrier", "veldhof-paid"])
    s.neighbour(LS, JARWEEK)
    for number, (_, behind) in enumerate(said, 1):
        s.report(number, behind)

# Days the records of a fault give that are not its first day, as days from the hand-out, each with the reason.
# test_long.py --days holds this against the records at its seeds.
NOT_SINCE = {
    "driver": {
        -20: "arrivals counted before the release with the fault, rightly",
        **dict.fromkeys((-10, -9), "the tip was set, rightly, before the second visit"),
        -8:
            "the day of the delivery; the row of the handover is wrong from the second visit on (HB-2487: not the day of the delivery)",
        **dict.fromkeys((-6, -2), "written or sent after the first wrong record"),
    },
    "order": {
        -20: "arrivals counted before the release with the fault, rightly",
        -10: "the day of the delivery, written rightly before the late message arrived (HB-2487: not the day of the delivery)",
        **dict.fromkeys((-8, -7, -6, -5, -2), "written or sent after the first wrong record"),
    },
    "parts": {
        -20: "arrivals counted before the release with the fault, rightly",
        **dict.fromkeys((-8, -7, -5),
            "the tip was set and the order delivered and handed over, rightly, before anything was charged twice"),
        -4: "the first charge of an order, which was right",
        **dict.fromkeys((-2, -1), "written after the first second charge"),
    },
    "sunday": {
        -20: "arrivals counted before the release with the fault, rightly",
        -14: "the tip was set, rightly, before the delivery",
        -9: "a payout line sent after the statement had left the entry out",
    },
    "window": {
        -20: "arrivals counted before the release with the fault, rightly",
        -11: "the day of the delivery; the payout line was written too early two days later (HB-2487: not the day of the delivery)",
    },
}
