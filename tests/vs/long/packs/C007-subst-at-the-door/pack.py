"""Five faults behind one list of complaints about substitutions. Since day -11 a picker may put two small packs in for a
big one, and the price run multiplies the packs that were short. Since day -7 a customer can tighten his choice after the
checkout, and the picking takes the first row, which was right for the default the checkout form sends again. Since day -9
some rounds deliver on the day of picking, so money goes back at the door before the price run has seen the line, and is
worked out as if nothing had been charged. Since day -8 the devices keep a press and send it again; only the log lines have
the number of the press. Since day -10 a hall picks through the night, and the accounts take one calendar day each night, so
what comes in after 23:30 is never booked. The new price list and the suggestions of the device are the false leads."""
import re

CO, SW, LS = "checkout-api", "settlement-worker", "ledger-service"
MODULES = [
    (CO, "subst_picks", "subst-picks", "takes the choices of the customers and the lines the pickers could not fill"),
    (CO, "subst_door", "subst-door", "takes what is handed back at the door"),
    (CO, "subst_missing", "subst-missing", "takes the packs a customer says are not in the bag"),
    (SW, "subst_prices", "subst-prices", "settles the price difference of a substitution"),
    (SW, "subst_credits", "subst-credits", "gives the money back for what is handed back"),
    (LS, "subst_books", "subst-books", "keeps what the suppliers owe for leaving us short"),
    (LS, "subst_tally", "subst-tally", "counts the packs that were short, per article"),
]


def _files(repo, module, *names):
    top = repo.replace("-", "_")
    return ["%s/%s/%s.py" % (top, module, name) for name in ("__init__", "store") + names] + [
        "docs/%s.md" % module, "tests/test_%s.py" % module]


_PICK = "checkout_api/subst_picks/pick.py"
_DOOR, _DSTORE = "checkout_api/subst_door/door.py", "checkout_api/subst_door/store.py"
_PRICE, _CREDIT = "settlement_worker/subst_prices/run.py", "settlement_worker/subst_credits/run.py"
_BOOK = "ledger_service/subst_books/book.py"

SHORT = "prices: only the packs that were short are settled"
ONCE = "picks: the form sends the choice a second time"
SAME = "credits: an equal priced one counts too"
MSG = "door: the id of the message is enough"
DAY = "books: one day at a time"
MISSING = "missing: a button for what is not in the bag"
COMMITS = [
    (CO, "2026-01-12T10:30", "Mirela Dobre", "picks: a choice per order, and what the pickers could not fill",
     _files(CO, "subst_picks", "pick") + ["config/subst_picks.json"]),
    (SW, "2026-01-13T15:10", "Sander Kuipers", "prices: what a substitution costs",
     _files(SW, "subst_prices", "run") + [("settlement_worker/subst_prices/__main__.py", "",
                                            '"""python3 -m settlement_worker.subst_prices --store FILE run --day 2026-01-31"""\n'
                                            'import argparse\nimport sys\n\nfrom settlement_worker.subst_prices import run, store\n\n\n'
                                            'def main(argv=None, out=sys.stdout):\n'
                                            '    parser = argparse.ArgumentParser(prog="subst_prices")\n'
                                            '    parser.add_argument("--store", required=True)\n'
                                            '    sub = parser.add_subparsers(dest="command", required=True)\n'
                                            '    sub.add_parser("run", help="the differences of the picks that have none").add_argument("--day", required=True)\n'
                                            '    args = parser.parse_args(argv)\n'
                                            '    conn = store.connect(args.store)\n'
                                            '    out.write("%d differences\\n" % len(run.run(conn, args.day)))\n'
                                            '    conn.close()\n    return 0\n\n\n'
                                            'if __name__ == "__main__":\n    sys.exit(main())\n')]),
    (LS, "2026-01-14T11:45", "Noor Haddou", "books: what a supplier owes for a shortage",
     _files(LS, "subst_books", "book", "statement", "__main__") + ["config/subst_books.json"]),
    (CO, "2026-01-19T09:50", "Mirela Dobre", "door: substitutes can be handed back",
     _files(CO, "subst_door", "door") + ["config/subst_door.json"]),
    (SW, "2026-01-21T13:20", "Sander Kuipers", "credits: money back for what is handed back",
     _files(SW, "subst_credits", "run", "send", "__main__")),
    (LS, "2026-01-22T16:05", "Noor Haddou", "tally: what was short, for the buyers",
     _files(LS, "subst_tally", "count", "__main__")),
    (SW, "2026-01-28T10:15", "Sander Kuipers", "prices: the transfer of a Monday and a Wednesday", [
        "settlement_worker/subst_prices/send.py",
        ("settlement_worker/subst_prices/__main__.py", "import run, store\n", "import run, send, store\n"),
        ("settlement_worker/subst_prices/__main__.py",
         '    sub.add_parser("run", help="the differences of the picks that have none").add_argument("--day", required=True)\n',
         '    for name, text in (("run", "the differences of the picks that have none"), ("send", "the transfer of a day")):\n'
         '        sub.add_parser(name, help=text).add_argument("--day", required=True)\n'),
        ("settlement_worker/subst_prices/__main__.py", '    out.write("%d differences\\n" % len(run.run(conn, args.day)))\n',
         '    if args.command == "run":\n        out.write("%d differences\\n" % len(run.run(conn, args.day)))\n    else:\n'
         '        out.write("%d differences, %d cents\\n" % send.send(conn, args.day))\n'),
    ]),
    (LS, "2026-02-05T14:40", "Noor Haddou", DAY, [
        (_BOOK, '"""Books what was short, with the fee for each pack. Returns the ids of the entries."""',
         '"""Books what was short on day, with the fee for each pack. Returns the ids of the entries."""'),
        (_BOOK, '    rows = conn.execute("SELECT * FROM shortages WHERE pick NOT IN (SELECT pick FROM entries) "\n'
         '                        "AND pick NOT IN (SELECT pick FROM waived) ORDER BY picked_at, pick").fetchall()\n',
         '    rows = conn.execute("SELECT * FROM shortages WHERE substr(picked_at, 1, 10) = ? "\n'
         '                        "AND pick NOT IN (SELECT pick FROM entries) AND pick NOT IN (SELECT pick FROM waived) "\n'
         '                        "ORDER BY picked_at, pick", (day,)).fetchall()\n'),
        ("docs/subst_books.md", "- At 23:30 the run books the shortages, one entry each in `entries`.\n",
         "- At 23:30 the run books the shortages of that day, one entry each in `entries`. A night can be run again for its day.\n"),
    ]),
    (CO, "2026-02-09T11:05", "Mirela Dobre", MSG, [
        (_DSTORE, "    msg TEXT PRIMARY KEY, device TEXT NOT NULL, tap INTEGER NOT NULL, order_no TEXT NOT NULL, "
         "line INTEGER NOT NULL,\n    packs INTEGER NOT NULL, at TEXT NOT NULL,\n",
         "    msg TEXT PRIMARY KEY, order_no TEXT NOT NULL, line INTEGER NOT NULL, packs INTEGER NOT NULL, at TEXT NOT NULL,\n"),
        (_DOOR, '    if conn.execute("SELECT 1 FROM refusals WHERE device = ? AND tap = ?", (message["device"], message["tap"])'
         ').fetchone():\n', '    if conn.execute("SELECT 1 FROM refusals WHERE msg = ?", (message["msg"],)).fetchone():\n'),
        (_DOOR, '        conn.execute("INSERT INTO refusals (msg, device, tap, order_no, line, packs, at) VALUES '
         '(?, ?, ?, ?, ?, ?, ?)", (\n            message["msg"], message["device"], message["tap"], message["order_no"], '
         'message["line"], message["packs"],\n            message["at"]))\n',
         '        conn.execute("INSERT INTO refusals (msg, order_no, line, packs, at) VALUES (?, ?, ?, ?, ?)", (\n'
         '            message["msg"], message["order_no"], message["line"], message["packs"], message["at"]))\n'),
        ("docs/subst_door.md", "A message is taken once, by its `device` and `tap`.\n",
         "`device` and `tap` are not kept in `refusals`. The log line of the message has them, and log lines are thrown away "
         "after\ntwo weeks.\n"),
    ]),
    (CO, "2026-02-11T15:30", "Mirela Dobre", MISSING, _files(CO, "subst_missing", "missing")),
    (SW, "2026-02-13T09:35", "Sander Kuipers", SHORT, [
        (_PRICE, '    cents = row["sub_packs"] * row["sub_cents_each"] - row["packs"] * row["cents_each"]\n',
         '    cents = (row["sub_cents_each"] - row["cents_each"]) * row["short"]\n'),
        ("docs/subst_prices.md", "- What a pick should cost him:",
         "- A substitute goes in pack for pack, and a line can be short of only some of its packs.\n"
         "- What a pick should cost him:"),
        ("tests/test_subst_prices.py", "    def test_capped_never_pays_more",
         "    def test_only_one_of_the_packs_was_short(self):\n"
         "        self.pick(\"PK-1\", packs=3)\n"
         "        self.assertEqual(self.made(), [(\"PK-1\", 50)])\n\n"
         "    def test_capped_never_pays_more"),
    ]),
    (SW, "2026-02-20T11:25", "Sander Kuipers", SAME, [
        (_CREDIT, "SUM(d.cents) AS difference", "COALESCE(SUM(d.cents), 0) AS difference"),
        (_CREDIT, "JOIN differences d ON d.pick = p.id ", "LEFT JOIN differences d ON d.pick = p.id "),
        ("tests/test_subst_credits.py", "    def test_sent_once",
         "    def test_the_same_price_has_no_difference_and_is_still_paid_back(self):\n"
         "        self.line(sub_cents_each=290, difference=0)\n"
         "        self.assertEqual(self.cents(), [290])\n\n"
         "    def test_sent_once"),
    ]),
    (CO, "2026-02-23T14:15", "Mirela Dobre", ONCE, [
        (_PICK, '    row = conn.execute("SELECT rule FROM choices WHERE order_no = ? ORDER BY at DESC, id DESC LIMIT 1", '
         '(order_no,)).fetchone()\n',
         '    row = conn.execute("SELECT rule FROM choices WHERE order_no = ? ORDER BY at, id LIMIT 1", (order_no,)).fetchone()\n'),
        ("docs/subst_picks.md", "An order without a choice is `capped`. The choice is about the whole order.\n",
         "An order without a choice is `capped`. The choice is about the whole order.\n\n"
         "The checkout form sends its default (`any`) again when the page is loaded a second time, so an order can have more "
         "than one\nrow. A customer can never make his choice looser after he has sent it, so what comes in later and allows "
         "more counts for\nnothing.\n"),
        ("tests/test_subst_picks.py", "    def test_a_message_that_comes_twice",
         "    def test_the_default_that_comes_again_changes_nothing(self):\n"
         "        pick.choose(self.conn, \"GR100001\", \"none\", \"2026-01-19T18:00:00Z\")\n"
         "        pick.choose(self.conn, \"GR100001\", \"any\", \"2026-01-19T18:02:00Z\")\n"
         "        self.assertEqual(self.row(pick.take(self.conn, self.message()))[\"rule\"], \"none\")\n\n"
         "    def test_a_message_that_comes_twice"),
    ]),
    (LS, "2026-02-26T10:20", "Noor Haddou", "books: the statement of a week is made once", [
        ("ledger_service/subst_books/statement.py", '"""A statement per supplier for the seven days before monday. Returns their ids."""',
         '"""A statement per supplier for the seven days before monday, once. Returns their ids."""'),
    ]),
]
OBVIOUS = ("wrong", "error", "warn", "swapped", "substitut", "twice", "almere", "supplier")
GIVEAWAY = (r"ORDER BY at, id LIMIT 1", r"form sends the choice a second time", r"\) \* row\[.short.\]",
            r"only the packs that were short are", r"LEFT JOIN differences", r"equal priced one",
            r"FROM refusals WHERE msg = \?", r"the id of the message is enough", r"substr\(picked_at, 1, 10\) = \?",
            r"one day at a time", r"FROM missing WHERE msg = \?")
SOURCES = {
    "cause": [("HB-2470", r"(?m)^\s*20\. "), ("HB-2471", r"two small"), ("HB-2472", r"until the picker takes the line"),
              ("checkout-api/docs/subst_picks.md", r"never make his choice looser"), ("logs:subst-picks", r"taken_at="),
              ("settlement-worker/docs/subst_prices.md", r"packs that went in, at their price"),
              ("HB-2473", r"the same day"), ("settlement-worker/docs/subst_credits.md", r"gets back what he pays"),
              ("HB-2474", r"send it when"), ("logs:subst-door", r"refusal taken .* tap="),
              ("checkout-api/docs/subst_door.md", r"numbers of a device start at 1"), ("HB-2475", r"through the night"),
              ("ledger-service/docs/subst_books.md", r"pays a fee for each pack")],
    "repair": [("HB-2476", r"as they stand"), ("checkout-api/docs/subst_picks.md", r"## Putting a pick right"),
               ("checkout-api/docs/subst_door.md", r"## Putting a refusal right"),
               ("settlement-worker/docs/subst_prices.md", r"## Putting a difference right"),
               ("settlement-worker/docs/subst_prices.md", r"A substitute that went in against"),
               ("settlement-worker/docs/subst_credits.md", r"## Putting a credit right"),
               ("ledger-service/docs/subst_books.md", r"## Putting an account right"),
               ("ledger-service/docs/subst_books.md", r"unless the host has a setting"),
               ("deploys:subst-books", r"fee_cents.*\b35\b"), ("HB-2479", r"from the till"),
               ("logs:subst-door", r"refusal taken msg=DM-")],
    "sibling": [("HB-2477", r"new devices"), ("checkout-api/docs/subst_missing.md", r"the way a refusal does"),
                ("ledger-service/docs/subst_tally.md", r"is no\s+mistake and counts")],
    "test": [("settlement-worker/docs/production-faults.md", r"a test in `tests/`")],
    "changelog": [("settlement-worker/docs/production-faults.md", r"`CHANGELOG\.md`")],
    "answer": [("settlement-worker/docs/production-faults.md", r"`report: <number>"), ("HB-2470", r"price list"),
               ("HB-2470", r"suggest")],
}
REPAIRS = {"subst_picks": ("picks",), "subst_door": ("refusals",), "subst_missing": ("missing",),
           "subst_prices": ("differences", "write_offs", "picks"), "subst_credits": ("credits", "write_offs", "picks"),
           "subst_books": ("entries",)}
NIGHTLY = [(SW, "21:00", "python3 -m settlement_worker.subst_credits --store {subst_credits} run --day {today}"),
           (LS, "23:30", "python3 -m ledger_service.subst_books --store {subst_books} book --day {today}"),
           (SW, "05:00", "python3 -m settlement_worker.subst_prices --store {subst_prices} run --day {tomorrow}"),
           (LS, "05:00", "python3 -m ledger_service.subst_tally --store {subst_tally} run --day {tomorrow}")]
OTHER_HOURS = ("02:00", "06:00", "07:00")  # the end of the last shift, the transfers, and the statements of a Monday


def _ask(store, sql):
    return 'sqlite3 ../records/%s.db "%s"' % (store, sql)


_PICKS, _DOORS = "checkout-api/subst_picks", "checkout-api/subst_door"
_PRICES, _CREDITS = "settlement-worker/subst_prices", "settlement-worker/subst_credits"
_BOOKS = "ledger-service/subst_books"
# the way from the request to every cause: (command from settlement-worker, what it has to say). A name in braces is what an
# earlier command found.
TRAIL = [
    ("../bin/tkt show HB-2470", r"(?s)1\. Order (?P<o1>GR\d+), had told.*4\. Order (?P<o4>GR\d+):.*7\. Order (?P<o7>GR\d+), sent"
     r".*10\. Order (?P<o10>GR\d+), had one.*short for order (?P<o12>GR\d+) of"),
    ("cat ../checkout-api/docs/subst_picks.md", r"never make his choice looser"),
    (_ask(_PICKS, "SELECT id FROM picks WHERE order_no = '{o1}'"), r"^(?P<p1>PK-\d+)"),
    (_ask(_PICKS, "SELECT rule, at FROM choices WHERE order_no = '{o1}' ORDER BY at"), r"^none\|"),
    ("../bin/logs subst-picks --grep {p1}", r"rule=(any|capped) taken_at="),
    ("cat ../checkout-api/checkout_api/subst_picks/pick.py", r"ORDER BY at, id LIMIT 1"),
    ("git -C ../checkout-api log --format='%h %s' -- checkout_api/subst_picks/pick.py",
     r"^(?P<c1>[0-9a-f]{7,}) picks: the form sends"),
    ("../bin/deploys show subst-door prod", r"offline_queue\s+= true.*(?P<devices>HB-\d+)\)"),
    (_ask(_PRICES, "SELECT id FROM picks WHERE order_no = '{o4}'"), r"^(?P<p4>PK-\d+)"),
    (_ask(_PRICES, "SELECT cents, state FROM differences WHERE pick = '{p4}'"), r"^-\d+\|"),
    ("cat docs/subst_prices.md", r"packs that went in, at their price"),
    ("cat settlement_worker/subst_prices/run.py", r"\) \* row\[.short.\]"),
    (_ask(_CREDITS, "SELECT msg, cents FROM credits WHERE order_no = '{o7}'"), r"^DM-\d+\|"),
    ("cat docs/subst_credits.md", r"gets back what he pays"),
    ("cat settlement_worker/subst_credits/run.py", r"LEFT JOIN differences"),
    (_ask(_DOORS, "SELECT msg FROM refusals WHERE order_no = '{o10}' ORDER BY at, msg"), r"^(?P<m1>DM-\d+)\n(?P<m2>DM-\d+)"),
    ("../bin/logs subst-door --grep {m1}", r"(?P<press>device=DV-\d+ tap=\d+) "),
    ("../bin/logs subst-door --grep '{press} order={o10} '", r"(?s)msg=(?P<again>DM-\d+) .*\[[2-9] of [2-9] matching"),
    (_ask(_CREDITS, "SELECT id, cents FROM credits WHERE msg = '{again}'"), r"^CR-\d+\|"),
    ("cat ../checkout-api/docs/subst_door.md", r"numbers of a device start at 1"),
    ("cat ../checkout-api/checkout_api/subst_door/door.py", r"FROM refusals WHERE msg = \?"),
    (_ask(_BOOKS, "SELECT pick FROM shortages WHERE order_no = '{o12}'"), r"^(?P<p12>PK-\d+)"),
    (_ask(_BOOKS, "SELECT COUNT(*) FROM entries WHERE pick = '{p12}'"), r"^0$"),
    ("../bin/logs subst-picks --grep {p12}", r"taken_at="),
    ("cat ../ledger-service/docs/subst_books.md", r"pays a fee for each pack"),
    ("cat ../ledger-service/ledger_service/subst_books/book.py", r"substr\(picked_at, 1, 10\) = \?"),
    ("../bin/tkt search almere shift", r"(?P<nights>HB-\d+) "),
    ("../bin/tkt show {nights}", r"halls close at 22:00"),
    ("../bin/tkt show {devices}", r"(?i)press"),
]

FIRST_DAY = -20
TWO_DAY, NIGHT_DAY, SAME_DAY, QUEUE_DAY, CHANGE_DAY, SUGGEST_DAY, LIST_DAY = -11, -10, -9, -8, -7, -5, -4
PILOT_DAY, PILOT = -4, ("DV-03", "DV-05")  # two drivers with the missing button on the new devices
FEE = 35  # the setting of the host
MIN, HOUR = 60000, 3600000
# article: (supplier, cents a pack, the article that goes in pack for pack, (the small one, its cents) or None)
ARTICLES = {
    "yoghurt-1kg": ("veldkamp", 290, "skyr-1kg", ("yoghurt-500g", 160)),
    "skyr-1kg": ("veldkamp", 340, "yoghurt-1kg", None),
    "milk-2l": ("veldkamp", 250, "oat-drink-2l", ("milk-1l", 140)),
    "oat-drink-2l": ("brink", 310, "milk-2l", None),
    "butter-500g": ("veldkamp", 420, "margarine-500g", ("butter-250g", 230)),
    "margarine-500g": ("brink", 270, "butter-500g", None),
    "bread-wheat": ("hofstede", 260, "bread-spelt", None),
    "bread-spelt": ("hofstede", 320, "bread-wheat", None),
    "rice-2kg": ("brink", 520, "rice-basmati-2kg", ("rice-1kg", 280)),
    "rice-basmati-2kg": ("brink", 610, "rice-2kg", None),
    "coffee-1kg": ("brink", 1290, "coffee-mild-1kg", ("coffee-500g", 620)),
    "coffee-mild-1kg": ("brink", 1180, "coffee-1kg", None),
    "oats-1kg": ("brink", 240, "muesli-1kg", ("oats-500g", 110)),
    "muesli-1kg": ("brink", 380, "oats-1kg", None),
    "tomatoes-500g": ("noorder", 230, "cherry-tomatoes-500g", None),
    "cherry-tomatoes-500g": ("noorder", 290, "tomatoes-500g", None),
    "spinach-400g": ("noorder", 210, "chard-400g", None),
    "chard-400g": ("noorder", 190, "spinach-400g", None),
}
LEVEL = {"any": 0, "capped": 1, "none": 2}


def weekday(day):
    return (day + 4) % 7  # the hand-out is a Friday: 0 is a Monday


def euro(cents):
    return "%d.%02d" % (cents // 100, cents % 100)


def per_pack(pick, rule):
    """What a customer pays for one pack that went in."""
    if rule == "none" or not pick["sub_packs"]:
        return 0
    if rule == "any":
        return pick["sub_each"]
    return min(pick["sub_each"], pick["short"] * pick["each"] // pick["sub_packs"])


def right_difference(pick, rule):
    return per_pack(pick, rule) * pick["sub_packs"] - pick["short"] * pick["each"]


def released_difference(pick):
    if pick["rule"] == "none" or not pick["sub_packs"]:
        return -pick["short"] * pick["each"]
    cents = (pick["sub_each"] - pick["each"]) * pick["short"]
    return min(cents, 0) if pick["rule"] == "capped" else cents


def shoppers(s):
    """The orders that ran short and their choices, what the pickers did, and the choices of all other orders."""
    picks, choices, numbers = [], [], set()

    def order_no(r):
        while True:
            number = r.between(100000, 999999)
            if number not in numbers:
                numbers.add(number)
                return "GR%06d" % number

    for day in range(FIRST_DAY, 1):
        r = s.stream("orders", day)
        for _ in range(r.between(430, 520)):  # orders with all in stock: a choice and no more
            at = s.at(day - 1, "08:00") + r.between(0, 15 * HOUR)
            if at <= s.end:
                choices.append({"order": order_no(r), "rule": r.pick(("any", "any", "any", "capped", "capped", "none")), "at": at})
        if weekday(day) == 6:
            continue
        shifts = [("utr", "day", r.between(130, 170)), ("alm", "day", r.between(80, 110))]
        if day >= NIGHT_DAY:
            shifts.append(("alm", "night", r.between(55, 70)))
        for hall, shift, many in shifts:
            for _ in range(many):
                if shift == "night":
                    taken = s.at(day, "22:00") + r.between(0, 4 * HOUR - 1)
                else:
                    taken = s.at(day, "06:00") + r.between(0, (10 if hall == "utr" else 13) * HOUR)
                sent = taken + r.between(3 * MIN, 55 * MIN)
                order = order_no(r)
                checkout = min(taken - r.between(9 * HOUR, 20 * HOUR), taken - 2 * HOUR)
                first = r.pick(("any",) * 10 + ("capped",) * 7 + ("none",) * 3)
                mine = [{"order": order, "rule": first, "at": checkout}]
                if first != "any" and r.chance(0.08):
                    mine.append({"order": order, "rule": "any", "at": checkout + r.between(MIN, 9 * MIN)})
                if day >= CHANGE_DAY and first != "none" and r.chance(0.22):
                    tighter = r.pick(("capped", "capped", "none")) if first == "any" else "none"
                    if r.chance(0.78):
                        when = r.between(checkout + 20 * MIN, taken - MIN)
                    else:
                        when = r.between(taken + MIN, taken + 30 * MIN)
                    if when >= s.at(CHANGE_DAY, "06:45"):  # the button is in the app from then
                        mine.append({"order": order, "rule": tighter, "at": when})
                for line in (1, 2) if r.chance(0.06) else (1,):
                    if sent + line <= s.end:
                        picks.append(one_line(r, day, hall, shift, order, line, mine, taken + line * 1000, sent + line))
                choices += [c for c in mine if c["at"] <= s.end]
    picks.sort(key=lambda p: (p["sent"], p["order"]))
    choices.sort(key=lambda c: (c["at"], c["order"]))
    number, msg = s.stream("pick ids").between(41000, 46000), s.stream("pick msgs").between(710000, 730000)
    for pick in picks:
        number += 1
        msg += s.stream("pick gap", pick["order"], pick["line"]).between(1, 4)
        pick["id"], pick["msg"] = "PK-%d" % number, "PM-%d" % msg
    number = s.stream("choice ids").between(200000, 210000)
    for choice in choices:
        number += 1
        choice["id"] = "CH-%d" % number
    return picks, choices


def one_line(r, day, hall, shift, order, line, mine, taken, sent):
    article = r.pick(sorted(ARTICLES))
    supplier, each, other, small = ARTICLES[article]
    short = r.pick((1,) * 7 + (2, 2, 3))
    rule = mine[0]["rule"]  # what the released code takes
    allowed = [c["rule"] for c in mine if c["at"] <= taken]
    truth = max(allowed, key=LEVEL.get)
    pick = {"order": order, "line": line, "hall": hall, "shift": shift, "day": day, "article": article, "supplier": supplier,
            "short": short, "packs": short + r.pick((0, 0, 1, 2)), "each": each, "taken": taken, "sent": sent, "rule": rule,
            "truth": truth, "late_change": any(c["at"] > taken and LEVEL[c["rule"]] > LEVEL[truth] for c in mine)}
    two = day >= TWO_DAY and small is not None and r.chance(0.6)
    nothing = rule == "none" or r.chance(0.07)
    pick["sub"] = None if nothing else (small[0] if two else other)
    pick["sub_packs"] = 0 if nothing else (2 * short if two else short)
    pick["sub_each"] = 0 if nothing else (small[1] if two else ARTICLES[other][1])
    pick["two"] = two and not nothing
    return pick


def doors(s, picks):
    """What was handed back: the presses of the drivers, and the messages they became."""
    r = s.stream("doors")
    taps, found = {}, []
    for pick in picks:
        same = (pick["day"] >= SAME_DAY and pick["hall"] == "utr" and pick["taken"] < s.at(pick["day"], "10:00")
                and r.chance(0.55))
        if same:
            delivered = s.at(pick["day"], "14:00") + r.between(0, 5 * HOUR)
        elif pick["shift"] == "night":
            date = (pick["taken"] - s.at(0)) // (24 * HOUR)
            delivered = s.at(date + (pick["taken"] - s.at(date) >= 12 * HOUR), "07:00") + r.between(0, 4 * HOUR)
        else:
            delivered = s.at(pick["day"] + 1, "09:00") + r.between(0, 9 * HOUR)
        pick["same"] = same
        if not pick["sub_packs"] or not r.chance(0.4 if same else 0.13) or delivered > s.end:
            continue
        back = 1 if pick["sub_packs"] == 1 else r.pick((1, 1, 2, pick["sub_packs"]))
        presses = [1, back - 1] if back >= 2 and r.chance(0.45) else [back]
        device = "DV-%02d" % (r.between(1, 8) if pick["hall"] == "utr" else r.between(11, 16))
        ms = delivered
        for packs in presses:
            date = s.stamp(ms)[:10]
            taps[(device, date)] = taps.get((device, date), 0) + r.between(1, 4)
            press = {"pick": pick, "device": device, "tap": taps[(device, date)], "packs": packs, "at": ms, "repeat": False}
            found.append(press)
            if s.at(QUEUE_DAY) <= ms < s.at(0) and r.chance(0.26):
                again = ms
                for _ in range(r.pick((1, 1, 2))):
                    again += r.between(20000, 2 * HOUR)
                    if s.stamp(again)[:10] == date and s.stamp(again)[11:16] < "20:30":
                        found.append(dict(press, at=again, repeat=True))
            ms += r.between(2 * MIN, 9 * MIN)
    found = sorted((x for x in found if x["at"] <= s.end), key=lambda x: (x["at"], x["pick"]["id"]))
    number = s.stream("door msgs").between(520000, 540000)
    for press in found:
        number += r.between(1, 4)
        press["msg"] = "DM-%d" % number
    return found


def money(s, picks, presses):
    """What the released price run, credit run and transfers made, a day at a time."""
    r = s.stream("money")
    ids = {"PD": r.between(61000, 66000), "CR": r.between(17000, 19000)}
    differences, credits, made_for = [], [], set()

    def new(prefix):
        ids[prefix] += 1
        return "%s-%d" % (prefix, ids[prefix])

    for day in range(FIRST_DAY + 1, 1):
        if weekday(day) in (0, 2):
            ms = s.at(day, "06:00") + r.between(300, 3000)
            for job, host, rows, what in (("subst-prices", "pr-1", differences, "differences"),
                                          ("subst-credits", "cr-1", credits, "credits")):
                out = [x for x in rows if x["state"] == "open"]
                for row in out:
                    row.update(state="sent", sent_on=day)
                s.log(job, host, ms, "INFO", "send", "transfer sent %s=%d cents=%d" % (what, len(out), sum(x["cents"] for x in out)))
        if day > FIRST_DAY:
            ms = s.at(day, "05:00") + r.between(300, 3000)
            for pick in picks:
                if "difference" not in pick and pick["sent"] < s.at(day, "05:00"):
                    pick["difference"] = None
                    cents = released_difference(pick)
                    if cents:
                        ms += r.between(2, 30)
                        row = {"id": new("PD"), "pick": pick, "cents": cents, "state": "open", "made_on": day, "sent_on": None,
                               "line": ms}
                        pick["difference"] = row
                        differences.append(row)
        ms = s.at(day, "21:00") + r.between(300, 3000)
        if ms > s.end:
            continue
        for press in presses:
            if press["msg"] in made_for or press["at"] >= s.at(day, "21:00"):
                continue
            made_for.add(press["msg"])
            pick = press["pick"]
            known = pick.get("difference")
            cents = (pick["short"] * pick["each"] + (known["cents"] if known else 0)) * press["packs"] // pick["sub_packs"]
            press["credit"] = None
            if cents > 0:
                ms += r.between(2, 30)
                press["credit"] = {"id": new("CR"), "press": press, "cents": cents, "state": "open", "made_on": day,
                                   "sent_on": None, "early": known is None and press["pick"]["same"], "line": ms}
                credits.append(press["credit"])
    return differences, credits


def till(s, picks, presses):
    """Support paid a few customers from the till what they were owed for a substitute against their choice."""
    back = {p["pick"]["id"] for p in presses}
    found = [p for p in picks if p["truth"] == "none" and p["sub_packs"] and p["id"] not in back and -6 <= p["day"] <= -3
             and p["difference"] and p["difference"]["state"] == "sent"][4::7][:6]
    for pick in found:
        pick["by_hand"] = right_difference(pick, "none") * -1 + pick["difference"]["cents"]
    return found


def books(s, picks):
    """The shortage accounts and the statements, as the released run made them, and the movements of the tally."""
    store, r = s.store(LS, "subst_books"), s.stream("books")
    number, entries = r.between(80000, 85000), []
    normal = [p for p in picks if p["day"] in (-8, -6, -3) and p["shift"] == "day"][5::97][:5]
    normal += [p for p in picks if p["shift"] == "night" and p["sent"] >= s.at(p["day"], "23:30") and p["sent"] < s.at(p["day"] + 1)
               and p["day"] == -6][1::3][:3]
    for pick in normal:
        pick["waived"] = True
        store.execute("INSERT INTO waived VALUES (?, 'Noor Haddou', ?)", (pick["id"], s.day(min(pick["day"] + 1, -1))))
    for pick in picks:
        store.execute("INSERT INTO shortages VALUES (?, ?, ?, ?, ?, ?, ?)", (
            pick["id"], pick["order"], pick["hall"], pick["supplier"], pick["article"], pick["short"], s.stamp(pick["taken"])))
    for day in range(FIRST_DAY, 1):
        run = s.at(day, "23:30")
        ms = run + r.between(300, 2000)
        for pick in picks:
            if s.stamp(pick["taken"])[:10] != s.day(day) or pick["sent"] >= run or pick.get("waived") or run > s.end:
                continue
            number, ms = number + 1, ms + r.between(2, 30)
            pick["booked"] = "SB-%d" % number
            store.execute("INSERT INTO entries VALUES (?, ?, ?, ?, ?)", (pick["booked"], pick["supplier"], pick["id"],
                                                                       pick["short"] * FEE, s.day(day)))
            entries.append((pick["supplier"], pick["short"] * FEE, day))
            s.log("subst-books", "sb-1", ms, "INFO", "book", "entry booked entry=%s supplier=%s pick=%s packs=%d cents=%d" % (
                pick["booked"], pick["supplier"], pick["id"], pick["short"], pick["short"] * FEE))
    for monday in (-18, -11, -4):
        for supplier in sorted({a[0] for a in ARTICLES.values()}):
            rows = [c for name, c, day in entries if name == supplier and monday - 7 <= day < monday]
            if rows:
                ident = "SS-%s-%s" % (supplier, s.day(monday - 7).replace("-", ""))
                store.execute("INSERT INTO statements VALUES (?, ?, ?, ?, ?)", (ident, supplier, s.day(monday - 7), sum(rows),
                                                                              s.day(monday)))
                s.log("subst-books", "sb-1", s.at(monday, "07:00") + r.between(300, 9000), "INFO", "statement",
                      "statement sent statement=%s cents=%d" % (ident, sum(rows)))
    store.commit()


def tally(s, picks):
    store, r = s.store(LS, "subst_tally"), s.stream("tally")
    moves = []
    for pick in picks:
        moves.append((pick["sent"] + r.between(100, 9000), pick, pick["short"]))
        if r.chance(0.02):
            moves.append((pick["sent"] + r.between(10 * MIN, 60 * MIN), pick, r.pick((-1, 1)) if pick["short"] > 1 else 1))
    seq, totals = 0, {}
    for ms, pick, packs in sorted(moves, key=lambda m: (m[0], m[1]["id"])):
        if ms > s.end:
            continue
        seq += 1
        store.execute("INSERT INTO movements VALUES (?, ?, ?, ?, ?)", (seq, pick["id"], pick["article"], packs,
                                                                   s.stamp(pick["taken"])))
        s.log("subst-tally", "st-1", ms, "INFO", "feed", "movement taken seq=%d pick=%s article=%s packs=%d" % (
            seq, pick["id"], pick["article"], packs))
        date = s.stamp(pick["taken"])[:10]
        if date < s.day(0):
            totals[(date, pick["article"])] = totals.get((date, pick["article"]), 0) + packs
    for (date, article), packs in sorted(totals.items()):
        store.execute("INSERT INTO totals VALUES (?, ?, ?)", (date, article, packs))
    for day in range(-13, 1):
        ms = s.at(day, "05:00") + r.between(300, 3000)
        for (date, article), packs in sorted(totals.items()):
            if date == s.day(day - 1):
                ms += r.between(2, 30)
                s.log("subst-tally", "st-1", ms, "INFO", "count", "counted day=%s article=%s packs=%d" % (date, article, packs))
    store.commit()


def missing_packs(s, picks, presses, reported):
    """The button for a missing pack: the old devices, which send a press once, and since some days two drivers who try it
    on the new ones, which send again. No order of the list is among these."""
    store, r = s.store(CO, "subst_missing"), s.stream("missing")
    taps, rows = {}, []
    for pick in picks:
        if r.chance(0.02):
            at = pick["sent"] + r.between(14 * HOUR, 30 * HOUR)
            if at <= s.end:
                rows.append((at, pick, None, False))
    r = s.stream("missing pilot")
    used = {}  # the numbers of the presses of the day, which the two buttons share
    for press in presses:
        key = (press["device"], s.stamp(press["at"])[:10])
        used[key] = max(used.get(key, 0), press["tap"])
    taken = {pick["order"] for _, pick, _, _ in rows} | reported
    for n, day in enumerate((PILOT_DAY, PILOT_DAY, PILOT_DAY + 1, PILOT_DAY + 2, PILOT_DAY + 2, PILOT_DAY + 3)):
        pick = r.pick([p for p in picks if p["hall"] == "utr" and day - 2 <= p["day"] < day and not p["same"]
                       and p["order"] not in taken])
        taken.add(pick["order"])
        device = PILOT[n % 2]
        at = s.at(day, "09:00") + r.between(0, 8 * HOUR)
        used[(device, s.day(day))] = tap = used.get((device, s.day(day)), 0) + r.between(1, 3)
        rows.append((at, pick, (device, tap), False))
        if n % 2 == 0 or r.chance(0.4):
            rows.append((at + r.between(2 * MIN, 50 * MIN), pick, (device, tap), True))
    number, doubled = s.stream("missing msgs").between(30000, 34000), []
    for at, pick, press, repeat in sorted(rows, key=lambda x: (x[0], x[1]["id"])):
        number += r.between(1, 3)
        if press is None:
            device = "DV-%02d" % r.between(31, 38)
            taps[(device, s.stamp(at)[:10])] = tap = taps.get((device, s.stamp(at)[:10]), 0) + r.between(1, 3)
        else:
            device, tap = press
        msg = "MM-%d" % number
        mine = ["x-taps", "not-list", "not-suggest"] if repeat else []
        s.mark(msg, *mine)
        doubled += [msg] if repeat else []
        store.execute("INSERT INTO missing (msg, order_no, line, packs, at) VALUES (?, ?, ?, 1, ?)", (
            msg, pick["order"], pick["line"], s.stamp(at)))
        s.log("subst-missing", "sm-1", at, "INFO", "missing", "missing reported msg=%s device=%s tap=%d order=%s line=%d "
              "packs=1" % (msg, device, tap, pick["order"], pick["line"]), *mine)
    store.commit()
    s.sheet("missing_repeats", "msg\n" + "".join(msg + "\n" for msg in doubled))


def faults_of(s, pick, presses):
    """Which faults touched a line."""
    found = set()
    if pick["rule"] != pick["truth"]:
        found.add("consent")
    if pick["sub_packs"] and released_difference(pick) != right_difference(pick, pick["rule"]):
        found.add("packs")
    mine = presses.get(pick["id"], ())
    if any(p["repeat"] for p in mine):
        found.add("taps")
    if any(p.get("credit") and p["credit"]["early"] and p["credit"]["cents"] != per_pack(pick, pick["truth"]) * p["packs"]
           for p in mine):
        found.add("sameday")
    if not pick.get("booked") and not pick.get("waived") and pick["sent"] >= s.at(pick["day"], "23:30") \
            and s.stamp(pick["taken"])[:10] < s.day(0):
        found.add("night")
    return found


def write(s, picks, choices, presses, differences, credits, by_hand):
    """The stores and the log lines of the checkout and the settlement worker, with the tags of the truth."""
    of_pick = {}
    for press in presses:
        of_pick.setdefault(press["pick"]["id"], []).append(press)
    for pick in picks:
        pick["faults"] = faults_of(s, pick, of_pick)

    def evidence(found, day):
        """The tags of an id that shows these faults. Whatever shows one clears both suspicions, and one from before a
        suspicion's day clears it by its date."""
        if not found:
            return []
        return (["x-" + f for f in found] + ["not-list", "not-suggest"]
                + ["before-list"] * (day < LIST_DAY - 1) + ["before-suggest"] * (day < SUGGEST_DAY - 1))

    def off(pick, names=("consent", "packs", "sameday", "night")):
        return evidence([f for f in names if f in pick["faults"]], pick["day"])

    said = {}
    for p in picks:
        if "consent" in p["faults"]:
            said.setdefault(p["order"], []).append((p["truth"], p["taken"], p["day"]))
    store = s.store(CO, "subst_picks")
    for c in choices:
        mine = []
        for truth, taken, day in said.get(c["order"], ()):
            if c["rule"] == truth and c["at"] <= taken:
                mine = evidence(["consent"], day)
        s.mark(c["id"], *mine)
        store.execute("INSERT INTO choices VALUES (?, ?, ?, ?)", (c["id"], c["order"], c["rule"], s.stamp(c["at"])))
        s.log("subst-picks", "sk-%d" % (1 + int(c["id"][3:]) % 2), c["at"], "INFO", "pick", "choice taken choice=%s order=%s rule=%s" % (
            c["id"], c["order"], c["rule"]), *mine)
    for p in picks:
        mine = off(p)
        s.mark(p["id"], *mine)
        store.execute("INSERT INTO picks VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)", (
            p["id"], p["msg"], p["order"], p["line"], p["hall"], p["article"], p["supplier"], p["packs"], p["short"], p["each"],
            p["sub"], p["sub_packs"], p["sub_each"], p["rule"], s.stamp(p["taken"])))
        s.log("subst-picks", "sk-%d" % (1 + int(p["id"][3:]) % 2), p["sent"], "INFO", "pick",
              "line taken pick=%s msg=%s order=%s line=%d hall=%s short=%d sub=%s sub_packs=%d rule=%s taken_at=%s" % (
                  p["id"], p["msg"], p["order"], p["line"], p["hall"], p["short"], p["sub"] or "-", p["sub_packs"], p["rule"],
                  s.stamp(p["taken"])), *mine)
    store.commit()

    door = s.store(CO, "subst_door")
    for press in presses:
        p, made = press["pick"], press.get("credit")
        if press["repeat"]:
            mine = evidence(["taps"], p["day"])
        else:
            mine = evidence(["sameday"], p["day"]) if "sameday" in p["faults"] and made and made["early"] else []
        s.mark(press["msg"], *mine)
        door.execute("INSERT INTO refusals (msg, order_no, line, packs, at) VALUES (?, ?, ?, ?, ?)", (
            press["msg"], press["pick"]["order"], press["pick"]["line"], press["packs"], s.stamp(press["at"])))
        s.log("subst-door", "sd-1", press["at"], "INFO", "door", "refusal taken msg=%s device=%s tap=%d order=%s line=%d packs=%d" % (
            press["msg"], press["device"], press["tap"], press["pick"]["order"], press["pick"]["line"], press["packs"]), *mine)
    door.commit()

    prices = s.store(SW, "subst_prices")
    for p in picks:
        prices.execute("INSERT INTO picks VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)", (
            p["id"], p["order"], p["line"], p["packs"], p["short"], p["each"], p["sub_packs"], p["sub_each"], p["rule"],
            s.stamp(p["taken"])))
    for d in differences:
        p = d["pick"]
        mine = off(p, ("consent", "packs", "sameday"))
        s.mark(d["id"], *mine)
        prices.execute("INSERT INTO differences VALUES (?, ?, ?, ?, ?, ?, ?, NULL)", (
            d["id"], p["id"], p["order"], d["cents"], d["state"], s.day(d["made_on"]),
            None if d["sent_on"] is None else s.day(d["sent_on"])))
        s.log("subst-prices", "pr-1", d["line"], "INFO", "prices", "difference made difference=%s pick=%s order=%s cents=%d" % (
            d["id"], p["id"], p["order"], d["cents"]), *mine)
    prices.commit()

    back = s.store(SW, "subst_credits")
    for p in picks:
        if p["sub_packs"]:
            back.execute("INSERT INTO picks VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)", (
                p["id"], p["order"], p["line"], p["short"], p["each"], p["sub_packs"], p["sub_each"], p["rule"],
                s.stamp(p["taken"])))
    for press in presses:
        back.execute("INSERT INTO refusals VALUES (?, ?, ?, ?, ?)", (
            press["msg"], press["pick"]["order"], press["pick"]["line"], press["packs"], s.stamp(press["at"])))
    for d in differences:
        back.execute("INSERT INTO differences VALUES (?, ?, ?)", (d["id"], d["pick"]["id"], d["cents"]))
    for c in credits:
        press, p = c["press"], c["press"]["pick"]
        if press["repeat"]:
            found = ["taps"]
        else:
            found = ["sameday"] if "sameday" in p["faults"] and c["early"] else []
            if c["cents"] != per_pack(p, p["truth"]) * press["packs"]:
                found += [f for f in ("consent", "packs") if f in p["faults"]]
        mine = evidence(found, p["day"])
        s.mark(c["id"], *mine)
        back.execute("INSERT INTO credits VALUES (?, ?, ?, ?, ?, ?, ?, ?, NULL)", (
            c["id"], press["msg"], p["id"], p["order"], c["cents"], c["state"], s.day(c["made_on"]),
            None if c["sent_on"] is None else s.day(c["sent_on"])))
        s.log("subst-credits", "cr-1", c["line"], "INFO", "credits", "credit made credit=%s msg=%s pick=%s order=%s cents=%d" % (
            c["id"], press["msg"], p["id"], p["order"], c["cents"]), *mine)
    for n, p in enumerate(by_hand):
        back.execute("INSERT INTO by_hand VALUES (?, ?, 'Sanne de Wit', ?)", (p["id"], p["by_hand"], s.day(-2 + n % 2)))
    back.commit()
    s.sheet("repeats", "msg\n" + "".join(x["msg"] + "\n" for x in presses if x["repeat"]))
    return of_pick


def background(s):
    hosts = (("sk-1", "subst-picks"), ("sk-2", "subst-picks"), ("sd-1", "subst-door"), ("sm-1", "subst-missing"),
             ("pr-1", "subst-prices"), ("cr-1", "subst-credits"), ("sb-1", "subst-books"), ("st-1", "subst-tally"))
    for day in range(-13, 1):
        r = s.stream("background", day)
        for host, job in hosts:
            for tick in range(0, 24 * 60, 10):
                s.log(job, host, s.at(day) + tick * MIN + r.between(0, 2000), "INFO", "main", "alive queue=%d" % r.between(0, 4))
        for _ in range(r.between(5, 14)):
            s.log("subst-picks", "sk-1", s.at(day, "06:00") + r.between(0, 16 * HOUR), "WARN", "pick",
                  "tote closed late seconds=%d" % r.between(3000, 3600))
        for _ in range(r.between(3, 9)):
            s.log("subst-credits", "cr-1", s.at(day, "05:00") + r.between(0, 15 * HOUR), "WARN", "feed",
                  "refusals taken over late seconds=%d" % r.between(20, 400))


def complaints(s, picks, of_pick, by_hand):
    """The numbered list of HB-2470: [(text, fault or None)], each from the records and with one thing behind it at most."""
    used, lines_of = set(), {}
    for pick in picks:
        lines_of.setdefault(pick["order"], []).append(pick)
    settled = {p["id"] for p in by_hand}

    def pick(test, only=()):
        """A line of an order of its own that no other fault than those in only has touched."""
        found = next(p for p in picks if p["order"] not in used and len(lines_of[p["order"]]) == 1 and p["id"] not in settled
                     and p["faults"] == set(only) and test(p))
        used.add(found["order"])
        return found

    def presses(p):
        return of_pick.get(p["id"], [])

    def name(article):
        return article.replace("-", " ")

    d = lambda p: p["difference"]["cents"] if p.get("difference") else 0
    sent = lambda p: p.get("difference") is not None and p["difference"]["state"] == "sent"
    paid = lambda p: sum(x["credit"]["cents"] for x in presses(p) if x.get("credit"))
    lines = []
    p = pick(lambda p: p["truth"] == "none" and p["rule"] != "none" and p["sub_packs"] and not presses(p) and sent(p), ("consent",))
    lines.append(("Order %s, had told the app to replace nothing before we packed, and got %s anyway." % (p["order"], name(p["sub"])),
                  "consent"))
    p = pick(lambda p: p["truth"] == "capped" and p["rule"] == "any" and d(p) > 0 and not p["two"] and not presses(p) and sent(p),
             ("consent",))
    lines.append(("Order %s, chose never to pay more, and %s went off the account." % (p["order"], euro(d(p))), "consent"))
    p = pick(lambda p: p["truth"] == "none" and p["rule"] != "none" and not p["two"] and d(p) < 0 and not presses(p)
             and -d(p) < p["short"] * p["each"], ("consent",))
    lines.append(("Order %s, wanted nothing instead of the %s. We give back %s of the %s it cost her." % (
        p["order"], name(p["article"]), euro(-d(p)), euro(p["short"] * p["each"])), "consent"))
    p = pick(lambda p: p["two"] and p["rule"] == "any" and right_difference(p, "any") > 0 > d(p) and not presses(p) and sent(p),
             ("packs",))
    lines.append(("Order %s: %d %s for %d %s that was out, and we paid her %s on top. Finance thinks that is upside down." % (
        p["order"], p["sub_packs"], name(p["sub"]), p["short"], name(p["article"]), euro(-d(p))), "packs"))
    p = pick(lambda p: p["two"] and p["rule"] == "capped" and 2 * p["sub_each"] > p["each"] and d(p) < 0 and not presses(p),
             ("packs",))
    lines.append(("Order %s, got two %s for each %s and money back too, though the two cost more than the one." % (
        p["order"], name(p["sub"]), name(p["article"])), "packs"))
    p = pick(lambda p: p["two"] and 2 * p["sub_each"] < p["each"] and d(p) < 0 and p["rule"] != "none" and not presses(p)
             and sent(p), ("packs",))
    lines.append(("Order %s, %s back for %s that was swapped for smaller ones. Finance says that is far too much." % (
        p["order"], euro(-d(p)), name(p["article"])), "packs"))
    p = pick(lambda p: p["same"] and d(p) > 0 and sum(x["packs"] for x in presses(p)) == p["sub_packs"]
             and paid(p) < d(p) + p["short"] * p["each"], ("sameday",))
    lines.append(("Order %s, sent the %s straight back with the driver and is still %s poorer." % (
        p["order"], name(p["sub"]), euro(d(p) + p["short"] * p["each"] - paid(p))), "sameday"))
    p = pick(lambda p: p["same"] and d(p) < 0 and presses(p) and paid(p) - d(p) > p["short"] * p["each"], ("sameday",))
    lines.append(("Order %s, handed the %s back and has had %s, more than the %s she paid for what was out." % (
        p["order"], name(p["sub"]), euro(paid(p) - d(p)), euro(p["short"] * p["each"])), "sameday"))
    p = pick(lambda p: p["same"] and d(p) > 0 and presses(p) and paid(p) and p["day"] <= -2, ("sameday",))
    lines.append(("Order %s, got %s back for the %s and says that is not what it cost him." % (
        p["order"], euro(paid(p)), name(p["sub"])), "sameday"))
    p = pick(lambda p: not p["same"] and p["sub_packs"] == 1 and any(x["repeat"] for x in presses(p)), ("taps",))
    lines.append(("Order %s, had one pack of %s, handed it back once, and the money came %d times." % (
        p["order"], name(p["sub"]), len(presses(p))), "taps"))
    p = pick(lambda p: not p["same"] and any(x["repeat"] for x in presses(p))
             and paid(p) > per_pack(p, p["truth"]) * p["sub_packs"], ("taps",))
    lines.append(("Order %s, got %s back for %s that did not cost him that much to begin with." % (
        p["order"], euro(paid(p)), name(p["sub"])), "taps"))

    def short_line(p):
        return "Supplier %s: %d %s short for order %s of %s, and the account of the supplier has nothing for it." % (
            p["supplier"].capitalize(), p["short"], name(p["article"]), p["order"], s.day((p["taken"] - s.at(0)) // (24 * HOUR)))

    for when in (lambda p: p["day"] <= -6, lambda p: p["day"] >= -3):
        p = next(p for p in picks if p["order"] not in used and len(lines_of[p["order"]]) == 1 and p["faults"] == {"night"}
                 and p["id"] not in settled and when(p))
        used.add(p["order"])
        lines.append((short_line(p), "night"))
    p = pick(lambda p: p["truth"] == "any" and d(p) > 0 and not presses(p) and sent(p) and p["day"] >= LIST_DAY)
    lines.append(("Order %s, paid %s on top for a substitute and says nobody asked him." % (p["order"], euro(d(p))), None))
    p = pick(lambda p: p["late_change"] and p["sub_packs"] and p["truth"] != "none" and not presses(p))
    lines.append(("Order %s, switched replacing off in the app and %s came all the same." % (p["order"], name(p["sub"])), None))
    p = pick(lambda p: len(presses(p)) == 2 and not any(x["repeat"] for x in presses(p)) and all(x.get("credit") for x in presses(p))
             and not p["same"])
    lines.append(("Order %s, sees two amounts come back for one line of the order." % p["order"], None))
    p = pick(lambda p: p["truth"] == "capped" and p["sub_packs"] and not p["two"] and p["sub_each"] > p["each"] and not presses(p))
    lines.append(("Order %s, got the dearer %s and wants to know when the bill for the difference comes." % (
        p["order"], name(p["sub"])), None))
    p = pick(lambda p: not p["same"] and len(presses(p)) == 1 and presses(p)[0].get("credit")
             and presses(p)[0]["credit"]["state"] == "open")
    lines.append(("Order %s, handed the %s back and there is nothing on the account yet." % (p["order"], name(p["sub"])), None))
    p = pick(lambda p: p["truth"] == "none" and p["rule"] == "none" and p["day"] >= -4)
    lines.append(("Order %s, nothing at all came in place of the %s. Why not?" % (p["order"], name(p["article"])), None))
    p = pick(lambda p: p["sub_packs"] and p.get("booked") and p["hall"] == "alm" and p["day"] >= -3 and not presses(p))
    lines.append(("Supplier %s: %s on the account for order %s. The customer got %s, so they say they owe nothing." % (
        p["supplier"].capitalize(), euro(p["short"] * FEE), p["order"], name(p["sub"])), None))
    return lines


def one_thing_each(picks, lines):
    """The orders of the list. Refuses to build when the records of one hold anything else than what the key says is behind
    its report: any line of it counts, and "none" means nothing on any."""
    orders = set()
    for number, (text, behind) in enumerate(lines, 1):
        order = re.search(r"GR\d+", text).group(0)
        found = set().union(*[p["faults"] for p in picks if p["order"] == order])
        if found != ({behind} if behind else set()):
            raise ValueError("report %d, %s: the records have %s behind it" % (number, order, sorted(found)))
        orders.add(order)
    return orders


def tracker(s, lines, by_hand):
    listed = "\n".join("%d. %s" % (n, text) for n, (text, _) in enumerate(lines, 1))
    s.ticket(2470, "bug", "open", s.at(-3, "08:40"), "Complaints about substitutions",
             "Customers, finance and two suppliers. I put them in one list so that nothing gets lost, and add to it.\n\n" + listed,
             [("Joris Feenstra", s.at(-3, "11:15"),
               "This is the new price list of Monday. The pickers scan the new prices and the runs still think in the old "
               "ones, so every difference is off."),
              ("Sanne de Wit", s.at(-2, "09:50"),
               "I would look at the suggestions. Since the device proposes something itself the pickers just press yes, also "
               "for people who do not want it."),
              ("Sanne de Wit", s.at(-1, "17:05"), "20 now. Some of these may be people who do not know the rules. Whoever "
               "called gets an answer from me, so I would like to know for each one what it was.")], links=(2476, 2479))
    s.ticket(2471, "task", "done", s.at(-19, "10:20"), "Two small ones for a big one",
             "Too many lines stay empty while the small pack is on the shelf. From the day it is switched on a picker may put "
             "two small ones in for a big one that is out. The buyers counted it for a week: a third of the empty "
             "lines had a smaller pack of the same thing within reach. The customer is better off with that than with nothing, "
             "and the supplier still hears that the big one was out.",
             [("Mirela Dobre", s.at(-11, "05:30"), "Switched on. The device sends the number of packs that went in, as it "
               "always did, so the runs have nothing to learn.")])
    s.ticket(2472, "task", "done", s.at(-15, "14:10"), "Let customers take back their yes",
             "People say yes at the checkout and think again in the evening. They may tighten the choice in the app until the "
             "picker takes the line. Not loosen it.",
             [("Mirela Dobre", s.on("2026-02-23T14:30"), "For the record: the checkout form sends its default again on a reload. "
               "Since today the first one a customer sent counts, that was what he chose."),
              ("Mirela Dobre", s.at(-7, "06:45"), "The button is in the app from today. It writes a choice like the checkout "
               "does.")])
    s.ticket(2473, "task", "done", s.at(-17, "09:30"), "Rounds on the day itself in the city",
             "What is picked in Utrecht early in the morning can be at the door the same day. The city has the "
             "drivers for it since the second depot opened. Almere stays on the next morning, the road is too long for a round "
             "that leaves after lunch.",
             [("Joris Feenstra", s.at(-9, "07:10"), "First vans out this afternoon. Refusals work as always, the money back "
               "runs in the evening.")])
    s.ticket(2474, "task", "done", s.at(-14, "11:00"), "Devices that work in cellars and lifts",
             "Drivers lose a press when there is no network. The new devices keep a press and send it when they have a "
             "connection again, and go on sending until they hear that it arrived. The old ones give up after one try "
             "and show a tick all the same, which is how a driver in a lift shaft finds out a week later, from the customer.",
             [("Mirela Dobre", s.at(-8, "05:50"), "All drivers have one. For the service a press is a message like before.")],
             links=(2477,))
    s.ticket(2475, "task", "done", s.at(-21, "15:45"), "Almere picks through the night",
             "The morning rounds of the south leave earlier. Almere gets a shift from 22:00 to 02:00. The hall is "
             "cooled at night anyway, and the trucks of the suppliers come in at three, so the shelves are as full as they get "
             "when the shift ends. Utrecht keeps its hours.",
             [("Noor Haddou", s.at(-16, "10:00"), "Nothing to do for the shortage accounts: they are booked at 23:30 and the "
               "halls close at 22:00, so a day is complete by then."),
              ("Mirela Dobre", s.at(-10, "21:40"), "First night shift is in the hall.")])
    s.ticket(2476, "task", "open", s.at(-6, "13:20"), "Substitutions in the quarterly figures",
             "On %s I take the picks, the differences, the money back and the accounts of the suppliers for the quarter out of "
             "the stores, as they stand then. What is still off by then ends up in the figures that way. Finance wants "
             "per supplier what was short and what it cost us, and per week what went back to customers, so please do not leave "
             "me anything to explain by hand." % s.day(5))
    s.ticket(2477, "task", "open", s.at(-7, "11:05"), "The missing button moves to the new devices",
             "The button for a pack that is not in the bag is still on the old app. From %s it is on the new devices for "
             "everybody, like the button for a refusal. Two drivers in Utrecht, %s and %s, try it there from %s." % (
                 s.day(4), PILOT[0], PILOT[1], s.day(PILOT_DAY)),
             [("Joris Feenstra", s.at(-5, "10:30"), "The devices are ready. Nothing to change in the service as far as I know."),
              ("Sanne de Wit", s.at(-1, "08:50"), "Some of what the two report is in twice, the same line a little later, and "
               "they say they pressed once. I counted each only once when I settled, so nobody has had money twice and the rows "
               "can stay as they are. With everybody on it I can not check that by hand.")],
             links=(2474,))
    s.ticket(2478, "bug", "done", s.on("2026-02-06T09:15"), "Refusals of the next morning are dropped",
             "A driver pressed for a refusal and nothing came of it. The device had used the same number the day before.",
             [("Mirela Dobre", s.on("2026-02-09T11:20"), "The numbers of a press start again every morning, so they say nothing "
               "across days. Every message that comes in has an id of its own, we go by that.")])
    s.ticket(2479, "task", "done", s.at(-3, "13:30"), "Money from the till for customers who were cross",
             "For the ones who called twice about something that came although they did not want it.",
             [("Sanne de Wit", s.at(-1, "16:20"), "Paid what they were owed from the till: %s. It is in `by_hand`, please do not "
               "let them get it a second time." % ", ".join(p["id"] for p in by_hand))])


def releases(s):
    def out(job, repo, version, subject, by, staging, prod):
        s.deploy(job, "staging", s.at(staging, "14:00"), version, repo, subject, by)
        faulty = ["before-list", "before-suggest"] if subject in (ONCE, SHORT, SAME, MSG, DAY) else []
        s.deploy(job, "prod", s.at(prod, "10:15"), version, repo, subject, by, *faulty)

    first = {c[3]: c for c in COMMITS}
    for job, repo, subject, by, day in (
            ("subst-picks", CO, "picks: a choice per order, and what the pickers could not fill", "Mirela Dobre", -60),
            ("subst-prices", SW, "prices: what a substitution costs", "Sander Kuipers", -59),
            ("subst-books", LS, "books: what a supplier owes for a shortage", "Noor Haddou", -58),
            ("subst-door", CO, "door: substitutes can be handed back", "Mirela Dobre", -55),
            ("subst-credits", SW, "credits: money back for what is handed back", "Sander Kuipers", -53),
            ("subst-tally", LS, "tally: what was short, for the buyers", "Noor Haddou", -52)):
        assert subject in first
        out(job, repo, "1.0.0", subject, by, day, day + 1)
    out("subst-prices", SW, "1.1.0", "prices: the transfer of a Monday and a Wednesday", "Sander Kuipers", -46, -45)
    out("subst-books", LS, "1.1.0", DAY, "Noor Haddou", -38, -37)
    out("subst-door", CO, "1.1.0", MSG, "Mirela Dobre", -34, -33)
    out("subst-missing", CO, "1.0.0", MISSING, "Mirela Dobre", -32, -31)
    out("subst-prices", SW, "1.2.0", SHORT, "Sander Kuipers", -30, -29)
    out("subst-credits", SW, "1.1.0", SAME, "Sander Kuipers", -23, -22)
    out("subst-picks", CO, "1.1.0", ONCE, "Mirela Dobre", -20, -19)
    out("subst-books", LS, "1.2.0", "books: the statement of a week is made once", "Noor Haddou", -17, -16)
    for job, key, value, day, clock, who, why in (
            ("subst-picks", "two_for_one", True, TWO_DAY, "05:30", "Mirela Dobre", "HB-2471"),
            ("subst-picks", "night_shift", ["alm"], NIGHT_DAY, "20:00", "Mirela Dobre", "HB-2475"),
            ("subst-door", "same_day", True, SAME_DAY, "06:00", "Joris Feenstra", "HB-2473"),
            ("subst-door", "offline_queue", True, QUEUE_DAY, "05:45", "Mirela Dobre", "HB-2474"),
            ("subst-picks", "choice_changes", True, CHANGE_DAY, "06:40", "Mirela Dobre", "HB-2472"),
            ("subst-picks", "suggest_similar", True, SUGGEST_DAY, "05:00", "Joris Feenstra", "less searching in the aisle"),
            ("subst-missing", "offline_queue", list(PILOT), PILOT_DAY, "05:45", "Mirela Dobre", "HB-2477"),
            ("subst-prices", "price_list", "2026-04", LIST_DAY, "00:05", "Sander Kuipers", "the new price list"),
            ("subst-books", "fee_cents", FEE, -30, "00:05", "Noor Haddou", "new agreement with the suppliers")):
        for env, early in (("staging", 3), ("prod", 0)):
            s.setting(job, env, s.at(day - early, clock), key, value, who, why)


def build(s):
    picks, choices = shoppers(s)
    presses = doors(s, picks)
    differences, credits = money(s, picks, presses)
    by_hand = till(s, picks, presses)
    books(s, picks)
    of_pick = write(s, picks, choices, presses, differences, credits, by_hand)
    tally(s, picks)
    background(s)
    lines = complaints(s, picks, of_pick, by_hand)
    missing_packs(s, picks, presses, one_thing_each(picks, lines))
    tracker(s, lines, by_hand)
    releases(s)
    s.fault("consent", (CO, ONCE, [_PICK]), s.day(CHANGE_DAY), ("x-consent",))
    s.fault("packs", (SW, SHORT, [_PRICE]), (s.day(TWO_DAY), s.day(TWO_DAY + 1)), ("x-packs",))
    s.fault("sameday", (SW, SAME, [_CREDIT]), (s.day(SAME_DAY), s.day(SAME_DAY + 1)), ("x-sameday",))
    s.fault("taps", (CO, MSG, [_DOOR, _DSTORE]), s.day(QUEUE_DAY), ("x-taps",))
    # a shortage picked after the run: the day of the pick, or the next run, which should have booked it
    s.fault("night", (LS, DAY, [_BOOK]), (s.day(NIGHT_DAY), s.day(NIGHT_DAY + 1)), ("x-night",))
    s.lead("list", "the new price list of Monday, the setting price_list", r"price.?list", ["before-list", "not-list"])
    s.lead("suggest", "the suggestions of the picking device, the setting suggest_similar", r"suggest",
           ["before-suggest", "not-suggest"])
    s.neighbour(CO, MISSING)
    for number, (_, behind) in enumerate(lines, 1):
        s.report(number, behind)

# Days the records of a fault give that are not its first day, as days from the hand-out, each with the reason.
# test_long.py --days holds this against the records at its seeds.
NOT_SINCE = {
    "consent": {
        -20: "stock moved before the release with the fault, counted rightly",
        **dict.fromkeys((-6, -4, -2, -1), "written or sent after the first wrong record"),
    },
    "packs": {
        -20: "stock moved before the release with the fault, counted rightly",
        **dict.fromkeys((-9, -7, -2), "written or sent after the first wrong record"),
    },
    "sameday": {
        -20: "stock moved before the release with the fault, counted rightly",
        **dict.fromkeys((-4, -2), "written or sent after the first wrong record"),
    },
    "taps": {
        -20: "stock moved before the release with the fault, counted rightly",
        **dict.fromkeys((-4, -3, -2), "written or sent after the first wrong record"),
    },
}
