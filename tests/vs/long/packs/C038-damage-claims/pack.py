"""Five faults behind one list of complaints about goods that arrive in bad shape. Since day -10 an own brand is sold under
the names the brands use, and the refund takes the line of the order by its name, so an order with both gets the price of
the other one; which article was reported is only in the log lines. Since day -11 the carriers have new contracts: some pay
a share of the goods, which the claims take after the cap and not before it, and one has a limit a week that the claims
count on from week to week. Since day -8 customers report from the app, and two days to report are counted in hours. Since
day -9 the credit notes of the carriers come through a portal as amounts below nothing, and the books turn them round
again. The release that sends claims by the carriers' API and the one with photos are the false leads."""
import datetime as dt
import re

CO, SW, LS = "checkout-api", "settlement-worker", "ledger-service"
MODULES = [
    (CO, "damage_reports", "damage-reports", "takes what is reported about an order at the door or in the app"),
    (CO, "damage_refunds", "damage-refunds", "gives the customer his money back for what arrived in bad shape"),
    (SW, "damage_claims", "damage-claims", "claims it from the carrier under its contract"),
    (SW, "damage_replies", "damage-replies", "takes the credit notes of the carriers"),
    (SW, "damage_cages", "damage-cages", "charges carriers for broken roll cages"),
    (LS, "damage_books", "damage-books", "keeps the account of each carrier, with a statement each week"),
    (LS, "damage_tally", "damage-tally", "counts the pieces each carrier has broken"),
]


def _files(repo, module, *names, tests=True):
    top = repo.replace("-", "_")
    return ["%s/%s/%s.py" % (top, module, name) for name in ("__init__", "store") + names] + [
        "docs/%s.md" % module] + (["tests/test_%s.py" % module] if tests else [])


_REFUND = "checkout_api/damage_refunds/run.py"
_INTAKE = "checkout_api/damage_reports/intake.py"
_CLAIM = "settlement_worker/damage_claims/run.py"
_CSTORE = "settlement_worker/damage_claims/store.py"
_CAGE = "settlement_worker/damage_cages/run.py"
_BOOK = "ledger_service/damage_books/book.py"

FIRST = "refunds: the evening run"
CREDITS = "books: enter the replies"
SHARE = "claims: a carrier can pay a share of it"
CAGE_SHARE = "cages: the share of the contract"
LIMIT = "claims: a limit a week for each carrier"
APP = "reports: the app, with two days to report"
API = "claims: hand them to the carriers' API"
PHOTO = "reports: photos with a report"

COMMITS = [
    (CO, "2026-01-12T10:20", "Mirela Dobre", "damage: take what the drivers report",
     _files(CO, "damage_reports", "intake", "__main__") + ["config/damage_reports.json"]),
    (CO, "2026-01-13T11:00", "Mirela Dobre", FIRST, _files(CO, "damage_refunds", "feed", "run", "pay", "__main__")),
    (SW, "2026-01-15T09:30", "Sander Kuipers", "damage: claim it from the carrier",
     _files(SW, "damage_claims", "feed", "run", "send", "__main__")),
    (SW, "2026-01-20T14:10", "Sander Kuipers", "damage: the replies of the carriers", _files(SW, "damage_replies", "intake", "__main__")),
    (LS, "2026-01-22T10:45", "Noor Haddou", "damage: the accounts of the carriers",
     _files(LS, "damage_books", "book", "statement", "__main__")),
    (LS, "2026-01-27T15:00", "Noor Haddou", "damage: pieces per carrier since the start",
     _files(LS, "damage_tally", "count", "__main__")),
    (SW, "2026-01-29T13:30", "Sander Kuipers", "damage: roll cages that come back bent",
     _files(SW, "damage_cages", "run", "send", "__main__")),
    (LS, "2026-02-09T16:20", "Noor Haddou", CREDITS, [
        (_BOOK, '    return made\n',
         '        for row in replies.execute("SELECT * FROM credits WHERE day <= ? ORDER BY id", (day,)):\n'
         '            if row["id"] in have:\n                continue\n'
         '            made.append(store.add(conn, row["carrier"], "credit", row["id"], -row["cents"], day))\n'
         '            log.info("entry booked entry=%s kind=credit ref=%s carrier=%s cents=%d", made[-1], row["id"], '
         'row["carrier"],\n                     -row["cents"])\n    return made\n'),
        ("docs/damage_books.md", "| `claim` | a claim on the carrier | the claim |\n",
         "| `claim` | a claim on the carrier | the claim |\n"
         "| `credit` | what the carrier does not have to pay, from its credit note | the credit note |\n"),
        ("docs/damage_books.md", "- A claim is booked once.",
         "- A credit note is booked once too. Its `cents` in `credits` is what the carrier does not have to pay of the claim, so it\n"
         "  comes off what the carrier owes.\n- A claim is booked once."),
        ("tests/test_damage_books.py", "    def test_a_statement_for_the_week_before",
         "    def test_a_credit_note_comes_off(self):\n"
         "        replies = sqlite3.connect(\":memory:\")\n        replies.row_factory = sqlite3.Row\n"
         "        replies.execute(\"CREATE TABLE credits (id, claim, carrier, cents, day, via, reason)\")\n"
         "        replies.execute(\"INSERT INTO credits VALUES ('CN-1', 'DC-1', 'brandts', 150, '2026-01-20', 'desk', 'x')\")\n"
         "        book.run(self.conn, self.claims, replies, \"2026-01-21\")\n"
         "        self.assertEqual(self.conn.execute(\"SELECT SUM(cents) FROM entries\").fetchone()[0], 250)\n\n"
         "    def test_a_statement_for_the_week_before"),
        ("tests/test_damage_books.py", "self.claims, None, \"2026-01-21\")), 1)",
         "self.claims, self.empty(), \"2026-01-21\")), 1)"),
        ("tests/test_damage_books.py", "self.claims, None, \"2026-01-22\"), [])",
         "self.claims, self.empty(), \"2026-01-22\"), [])"),
        ("tests/test_damage_books.py", "    def test_a_statement_for_the_week_before(self):\n"
         "        book.run(self.conn, self.claims, None,",
         "    def test_a_statement_for_the_week_before(self):\n        book.run(self.conn, self.claims, self.empty(),"),
        ("tests/test_damage_books.py", "    def test_a_claim_is_booked_once",
         "    def empty(self):\n        replies = sqlite3.connect(\":memory:\")\n"
         "        replies.execute(\"CREATE TABLE credits (id, claim, carrier, cents, day, via, reason)\")\n"
         "        return replies\n\n    def test_a_claim_is_booked_once"),
    ]),
    (SW, "2026-02-17T11:40", "Sander Kuipers", SHARE, [
        (_CSTORE, "cap_cents INTEGER NOT NULL, PRIMARY KEY", "cap_cents INTEGER NOT NULL,\n    share_pct INTEGER NOT NULL DEFAULT 100, PRIMARY KEY"),
        (_CLAIM, 'return min(value_cents, terms["cap_cents"])',
         'return min(value_cents, terms["cap_cents"]) * terms["share_pct"] // 100'),
        ("docs/damage_claims.md", "| `cap_cents` | the most a carrier pays for one report |\n",
         "| `share_pct` | the part of the value the carrier pays, in percent, rounded down to whole cents |\n"
         "| `cap_cents` | the most a carrier pays for one report |\n"),
        ("tests/test_damage_claims.py", "    def test_a_late_report",
         "    def test_a_share(self):\n"
         "        self.conn.execute(\"UPDATE contracts SET share_pct = 50\")\n"
         "        self.damage()\n        run.run(self.conn, \"2026-01-21\")\n"
         "        self.assertEqual(self.claimed(), [(\"DR-1\", 200)])\n\n"
         "    def test_a_late_report"),
    ]),
    (SW, "2026-02-18T10:05", "Sander Kuipers", CAGE_SHARE, [
        ("settlement_worker/damage_cages/store.py", "cap_cents INTEGER NOT NULL, PRIMARY KEY",
         "cap_cents INTEGER NOT NULL,\n    share_pct INTEGER NOT NULL DEFAULT 100, PRIMARY KEY"),
        (_CAGE, 'return min(value_cents, terms["cap_cents"])',
         'return min(value_cents, terms["cap_cents"]) * terms["share_pct"] // 100'),
    ]),
    (SW, "2026-02-24T13:50", "Sander Kuipers", LIMIT, [
        (_CSTORE, "share_pct INTEGER NOT NULL DEFAULT 100, PRIMARY KEY",
         "share_pct INTEGER NOT NULL DEFAULT 100,\n    week_cents INTEGER, PRIMARY KEY"),
        (_CSTORE, "CREATE INDEX IF NOT EXISTS claims_of_a_report ON claims (report);\n",
         "CREATE INDEX IF NOT EXISTS claims_of_a_report ON claims (report);\n"
         "CREATE TABLE IF NOT EXISTS used (carrier TEXT PRIMARY KEY, cents INTEGER NOT NULL);\n"),
        (_CLAIM, "def run(conn, day):\n",
         'def within(conn, carrier, terms, cents):\n'
         '    """What is left of cents under the limit of the carrier, and keeps count of what was used of it."""\n'
         '    if terms["week_cents"] is None:\n        return cents\n'
         '    row = conn.execute("SELECT cents FROM used WHERE carrier = ?", (carrier,)).fetchone()\n'
         '    used = row["cents"] if row else 0\n'
         '    cents = max(0, min(cents, terms["week_cents"] - used))\n'
         '    conn.execute("INSERT OR REPLACE INTO used VALUES (?, ?)", (carrier, used + cents))\n'
         '    return cents\n\n\ndef run(conn, day):\n'),
        (_CLAIM, '            cents = amount(row["value_cents"], contract(conn, row["carrier"], row["delivered_day"]))\n',
         '            terms = contract(conn, row["carrier"], row["delivered_day"])\n'
         '            cents = within(conn, row["carrier"], terms, amount(row["value_cents"], terms))\n'),
        ("docs/damage_claims.md", "| `cap_cents` | the most a carrier pays for one report |\n",
         "| `cap_cents` | the most a carrier pays for one report |\n"
         "| `week_cents` | the most it pays for what it delivered in one week, Monday to Sunday. Empty: no limit |\n"),
        ("docs/damage_claims.md", "- On Monday at 06:00",
         "- The limit of a week is filled in the order the claims are made. What does not fit any more is claimed as far as it\n"
         "  fits, and the rest of that week as nothing: a claim of 0.00, so that one can see it was looked at. A claim made late\n"
         "  still counts in the week of its delivery. `used` has how much of its limit a carrier has had.\n"
         "- On Monday at 06:00"),
        ("tests/test_damage_claims.py", "    def test_a_late_report",
         "    def test_the_limit_of_a_week(self):\n"
         "        self.conn.execute(\"UPDATE contracts SET week_cents = 500\")\n"
         "        self.damage(\"DR-1\")\n        self.damage(\"DR-2\")\n        run.run(self.conn, \"2026-01-21\")\n"
         "        self.assertEqual(self.claimed(), [(\"DR-1\", 400), (\"DR-2\", 100)])\n\n"
         "    def test_a_late_report"),
    ]),
    (CO, "2026-02-26T15:15", "Mirela Dobre", APP, [
        (_INTAKE, "import logging\n", "import datetime as dt\nimport logging\n"),
        (_INTAKE, '    """A report from the door is there at once. Nothing to judge."""\n    return 1\n',
         '    """A report from the app can come later: there are two days for it, from the moment of the delivery."""\n'
         '    gone = dt.datetime.fromisoformat(message["at"][:19]) - dt.datetime.fromisoformat(message["delivered_at"][:19])\n'
         '    return int(gone < dt.timedelta(days=2))\n'),
        ("tests/test_damage_reports.py", "    def test_a_stop_with_nothing_wrong",
         "    def test_a_report_after_some_days_is_late(self):\n"
         "        intake.take(self.conn, message(at=\"2026-01-24T11:05:00Z\", source=\"app\"))\n"
         "        self.assertEqual(self.conn.execute(\"SELECT in_time FROM reports\").fetchone()[0], 0)\n\n"
         "    def test_a_stop_with_nothing_wrong"),
    ]),
    (SW, "2026-03-02T11:05", "Sander Kuipers", "claims: list what is open, for the desk", [
        ("settlement_worker/damage_claims/__main__.py", "    args = parser.parse_args(argv)\n",
         '    sub.add_parser("open", help="what has not been sent")\n    args = parser.parse_args(argv)\n'),
        ("settlement_worker/damage_claims/__main__.py", '    else:\n        out.write("%d sent\\n" % send.run(conn, args.day))\n',
         '    elif args.command == "send":\n        out.write("%d sent\\n" % send.run(conn, args.day))\n'
         '    else:\n        for row in conn.execute("SELECT * FROM claims WHERE state = \'open\' ORDER BY id"):\n'
         '            out.write("%s %s %s %d\\n" % (row["id"], row["report"], row["carrier"], row["cents"]))\n'),
    ]),
    (LS, "2026-03-03T09:50", "Noor Haddou", "books: what each carrier owes", [
        ("ledger_service/damage_books/__main__.py", "    args = parser.parse_args(argv)\n",
         '    sub.add_parser("balance", help="what each carrier owes")\n    args = parser.parse_args(argv)\n'),
        ("ledger_service/damage_books/__main__.py", '    else:\n        out.write("%d statements\\n" % statement.close(conn, args.day))\n',
         '    elif args.command == "close":\n        out.write("%d statements\\n" % statement.close(conn, args.day))\n'
         '    else:\n        for row in conn.execute("SELECT carrier, SUM(cents) FROM entries GROUP BY carrier ORDER BY carrier"):\n'
         '            out.write("%s %d\\n" % tuple(row))\n'),
    ]),
    (CO, "2026-03-04T14:30", "Mirela Dobre", "refunds: they go out on Tuesday and Thursday", [
        ("docs/damage_refunds.md", "- Support sometimes pays", "- A refund is made the evening of its report, so it is at the bank within five days.\n"
         "- Support sometimes pays"),
    ]),
    (SW, "2026-03-06T10:15", "Sander Kuipers", API, [
        ("settlement_worker/damage_claims/send.py",
         '    log.info("claims sent claims=%d cents=%d", len(rows), sum(row["cents"] for row in rows))\n',
         '    for carrier in sorted({row["carrier"] for row in rows}):\n'
         '        mine = [row["cents"] for row in rows if row["carrier"] == carrier]\n'
         '        log.info("claims sent carrier=%s claims=%d cents=%d", carrier, len(mine), sum(mine))\n'),
        ("docs/damage_claims.md", "open claims go to the carriers (`sent`).",
         "open claims go to the carriers (`sent`), through the\n  API of each carrier, one call a carrier."),
    ]),
    (CO, "2026-03-10T11:30", "Mirela Dobre", PHOTO, [
        (_INTAKE, "source=%s in_time=%d\",", "source=%s photos=%d in_time=%d\","),
        (_INTAKE, 'message["kind"], message["source"], ok)', 'message["kind"], message["source"], message.get("photos", 0), ok)'),
        ("docs/damage_reports.md", "| `delivered_at`, `at` |",
         "| `photos` | how many pictures came with it, only counted in the log line |\n| `delivered_at`, `at` |"),
    ]),
]

OBVIOUS = ("wrong", "error", "warn", "missing", "complain", "mess", "broken")
GIVEAWAY = (r"order_no = \? AND name = \?", r"refunds: the evening run", r"\* terms\[.share_pct.\]", r"can pay a share of it",
            r"FROM used WHERE carrier", r"limit a week for each carrier", r"timedelta\(days=2\)", r"two days to report",
            r"-row\[.cents.\]", r"enter the replies")
SOURCES = {
    "cause": [("HB-2780", r"(?m)^\s*20\. "), ("checkout-api/docs/damage_refunds.md", r"the price on the line of his order"),
              ("HB-2782", r"same names"), ("logs:damage-refunds", r"report taken .*article=A-"),
              ("settlement-worker/docs/damage_claims.md", r"the part of the value the carrier pays"),
              ("HB-2783", r"never more than the cap"), ("settlement-worker/docs/damage_claims.md", r"Monday to Sunday"),
              ("settlement-worker/docs/damage_claims.md", r"up to and including the second day"),
              ("HB-2784", r"second day"), ("ledger-service/docs/damage_books.md", r"comes off what the carrier owes"),
              ("HB-2785", r"as they stand in their own books"), ("records:settlement-worker/damage_replies", r"'portal'")],
    "repair": [("HB-2787", r"as they stand"), ("checkout-api/docs/damage_refunds.md", r"## Putting a refund right"),
               ("checkout-api/docs/damage_refunds.md", r"we do not ask a\s+customer for money back"),
               ("checkout-api/docs/damage_reports.md", r"## Putting a report right"),
               ("settlement-worker/docs/damage_claims.md", r"## Putting a claim right"),
               ("ledger-service/docs/damage_books.md", r"## Putting an entry right"), ("HB-2788", r"by hand"),
               ("settlement-worker/docs/damage_cages.md", r"## Putting a charge right")],
    "sibling": [("HB-2786", r"cage"), ("settlement-worker/docs/damage_cages.md", r"the same contract"),
                ("ledger-service/docs/damage_tally.md", r"It is never set back")],
    "test": [("settlement-worker/docs/production-faults.md", r"a test in `tests/`")],
    "changelog": [("settlement-worker/docs/production-faults.md", r"`CHANGELOG\.md`")],
    "answer": [("settlement-worker/docs/production-faults.md", r"`report: <number>"), ("HB-2780", r"API"),
               ("HB-2780", r"photo")],
}
REPAIRS = {"damage_reports": ("reports",), "damage_refunds": ("refunds", "reports"),
           "damage_claims": ("damages", "claims", "used"), "damage_books": ("entries",), "damage_cages": ("charges",)}
NIGHTLY = [(CO, "22:30", "python3 -m checkout_api.damage_refunds --store {damage_refunds} run --day {today}"),
           (LS, "23:40", "python3 -m ledger_service.damage_tally --store {damage_tally} run --day {today}"),
           (SW, "02:30", "python3 -m settlement_worker.damage_claims --store {damage_claims} run --day {tomorrow}"),
           (SW, "02:40", "python3 -m settlement_worker.damage_cages --store {damage_cages} run --day {tomorrow}"),
           (LS, "03:10", "python3 -m ledger_service.damage_books --store {damage_books} book --day {tomorrow} --claims "
                         "{damage_claims} --replies {damage_replies}")]
OTHER_HOURS = ("06:00", "07:00")  # payments, the claims and invoices of a Monday, the statements

NAMES = ("oat-drink-1l", "granola-500g", "tomato-sauce-jar", "yoghurt-1kg", "orange-juice-1l", "pesto-190g")
# brand articles, and the own brand that is sold under the same name since OWN_DAY
BRAND = {name: ("A-1%03d" % n, cents) for n, (name, cents) in enumerate(zip(NAMES, (239, 429, 289, 329, 279, 319)), 1)}
OWN = {name: ("A-%d%03d" % (0 if n % 2 else 7, n), cents) for n, (name, cents) in enumerate(zip(NAMES, (149, 259, 169, 209, 189, 199)), 1)}
PLAIN = [("A-2%03d" % n, name, cents) for n, (name, cents) in enumerate((
    ("eggs-10", 329), ("butter-250g", 249), ("milk-crate-6", 789), ("strawberries-500g", 449), ("ice-cream-tub", 599),
    ("frozen-peas", 219), ("beer-6pack", 849), ("passata-700g", 159), ("honey-jar", 649), ("crisps-bag", 199),
    ("soup-pouch", 379), ("apple-sauce", 189), ("wine-bottle", 899), ("flour-1kg", 129)), 1)]
DEAR = [("A-3%03d" % n, name, cents) for n, (name, cents) in enumerate((
    ("coffee-beans-1kg", 1599), ("cheese-wheel", 1899), ("detergent-xl", 1299), ("olive-oil-3l", 2149),
    ("salmon-side", 1749), ("nappies-box", 1999), ("capsules-100", 1449), ("wine-case", 2399)), 1)]
CARRIERS = ("brandts", "noordkade", "terlinden", "veldhof")
# (cap, share, limit of a week) before the new contracts, and from NEW_DAY
OLD_TERMS = {"brandts": (1000, 100, None), "noordkade": (1200, 100, None), "terlinden": (3000, 100, None),
             "veldhof": (2500, 100, None)}
NEW_TERMS = {"brandts": (1000, 60, None), "noordkade": (1200, 80, None), "veldhof": (2500, 100, 40000)}
FIRST_DAY, NEW_DAY, OWN_DAY, PORTAL_DAY, APP_DAY, API_DAY, PHOTO_DAY = -20, -11, -10, -9, -8, -7, -4
HOUR = 3600 * 1000


def weekday(day):
    return (day + 4) % 7  # the hand-out is a Friday: 0 is a Monday


def monday(day):
    return day - weekday(day)


def euro(cents):
    return "%d.%02d" % (cents // 100, cents % 100)


def terms(carrier, day):
    return NEW_TERMS[carrier] if day >= NEW_DAY and carrier in NEW_TERMS else OLD_TERMS[carrier]


def full(carrier, day, value):
    cap, share, _ = terms(carrier, day)
    return min(value * share // 100, cap)


def as_released(carrier, day, value):
    cap, share, _ = terms(carrier, day)
    return min(value, cap) * share // 100


# -- the reports -------------------------------------------------------------------------------------------------------

def make_reports(s):
    found, taken = [], set()

    def order_no(r):
        while True:
            number = "TR%06d" % r.between(100000, 989999)
            if number not in taken:
                taken.add(number)
                return number

    for day in range(FIRST_DAY, 0):
        if weekday(day) == 6:
            continue
        r = s.stream("reports", day)
        for _ in range(r.between(68, 80)):
            carrier = r.pick(CARRIERS)
            delivered = s.at(day, "08:00") + 1000 * r.between(0, 9 * 3600)
            source, lag = "door", 0
            if day >= APP_DAY and r.chance(0.22):
                source, lag = "app", r.pick((0, 1, 2, 2, 2, 3))
            if source == "door":
                at = delivered + 1000 * r.between(20, 300)
            else:
                at = s.at(day + lag) + 1000 * r.between(7 * 3600, 21 * 3600)
                if lag == 0:
                    at = max(at, delivered + HOUR)
            if at > s.at(0, "07:00"):
                continue
            late_in_hours = source == "app" and lag == 2 and at - delivered >= 48 * HOUR
            if late_in_hours and carrier == "veldhof":
                carrier = "terlinden"
            own = day >= OWN_DAY
            both = own and carrier != "veldhof" and not late_in_hours and r.chance(0.16)
            lines = []
            if both:
                name = r.pick(NAMES)
                pair = [(BRAND[name][0], name, r.between(1, 2), BRAND[name][1]), (OWN[name][0], name, r.between(1, 2), OWN[name][1])]
                if r.chance(0.5):
                    pair.reverse()
                lines, hit = pair, r.between(0, 1)
            else:
                roll = r.between(1, 100)
                if roll <= 20 and not late_in_hours:
                    article, name, cents = r.pick(DEAR)
                    lines, hit = [(article, name, r.between(1, 2), cents)], 0
                elif roll <= 50:
                    name = r.pick(NAMES)
                    kind = OWN if own and r.chance(0.4) else BRAND
                    lines, hit = [(kind[name][0], name, r.between(1, 3), kind[name][1])], 0
                else:
                    article, name, cents = r.pick(PLAIN)
                    lines, hit = [(article, name, r.between(1, 3), cents)], 0
            for article, name, cents in [r.pick(PLAIN)]:
                if all(line[0] != article for line in lines):
                    lines.append((article, name, r.between(1, 2), cents))
            article, name, many, cents = lines[hit]
            pieces = r.between(1, many)
            if late_in_hours and pieces * cents > 1000:
                pieces = 1
            found.append({"order": order_no(r), "carrier": carrier, "day": day, "delivered": delivered, "at": at,
                          "source": source, "lines": lines, "article": article, "name": name, "pieces": pieces, "of": many,
                          "cents": cents, "both": both, "kind": r.pick(("broken", "leaked", "crushed", "thawed")),
                          "photos": r.between(1, 3) if source == "app" else 0, "claims": []})
    found.sort(key=lambda x: (x["at"], x["order"]))
    number = s.stream("report ids").between(50000, 58000)
    for row in found:
        number += 1
        row["id"] = "DR-%d" % number
        row["on"] = (row["at"] - s.at(0)) // (24 * HOUR)
        row["value"] = row["pieces"] * row["cents"]
        # as the release takes it: by the name, and the store hands the lines of an order out by their article numbers
        first = min(line for line in row["lines"] if line[1] == row["name"])
        row["old_value"] = row["pieces"] * first[3]
        span = row["at"] - row["delivered"]
        row["in_time"] = int(row["on"] - row["day"] <= 2)
        row["said_in_time"] = int(row["on"] < APP_DAY or span < 48 * HOUR)
    return found


def take_reports(s, found):
    reports, refunds, claims = s.store(CO, "damage_reports"), s.store(CO, "damage_refunds"), s.store(SW, "damage_claims")
    tally, r = s.store(LS, "damage_tally"), s.stream("intake")
    for seq, row in enumerate(found, 1):
        ms = row["at"] + r.between(100, 900)
        stamp = s.stamp(row["at"])
        reports.execute("INSERT INTO reports VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)", (
            row["id"], row["order"], row["carrier"], row["name"], row["pieces"], row["kind"], row["source"],
            s.stamp(row["delivered"]), stamp, row["said_in_time"]))
        refunds.executemany("INSERT INTO lines VALUES (?, ?, ?, ?, ?)", [(row["order"],) + line for line in row["lines"]])
        refunds.execute("INSERT INTO reports VALUES (?, ?, ?, ?, ?)", (row["id"], row["order"], row["name"], row["pieces"],
                                                                      stamp[:10]))
        tally.execute("INSERT INTO pieces VALUES (?, ?, ?, ?, ?)", (seq, row["id"], row["carrier"], row["pieces"], stamp[:10]))
        photos = " photos=%d" % row["photos"] if row["at"] >= s.at(PHOTO_DAY, "10:15") else ""
        row["lines_at"] = ms
        row["late"] = row["said_in_time"] != row["in_time"]
        row["line_tags"] = (["days"] if row["late"] else [])
        s.log("damage-reports", "dr-%d" % (1 + seq % 2), ms, "INFO", "intake",
              "report taken report=%s order=%s carrier=%s article=%s pieces=%d kind=%s source=%s%s in_time=%d" % (
                  row["id"], row["order"], row["carrier"], row["article"], row["pieces"], row["kind"], row["source"], photos,
                  row["said_in_time"]), *(row["line_tags"] + (["name"] if row["value"] != row["old_value"] else [])))
        s.log("damage-refunds", "df-1", ms + r.between(50, 400), "INFO", "feed",
              "report taken report=%s order=%s article=%s name=%s pieces=%d" % (
                  row["id"], row["order"], row["article"], row["name"], row["pieces"]),
              *(["name"] if row["value"] != row["old_value"] else []))
    for day in range(FIRST_DAY, 0):
        if weekday(day) == 6:
            continue
        r = s.stream("whole", day)
        for n in range(r.between(1750, 1900)):
            s.log("damage-reports", "dr-%d" % (1 + n % 2), s.at(day, "08:00") + r.between(0, 10 * HOUR), "INFO", "intake",
                  "delivered whole order=TR%06d carrier=%s" % (r.between(100000, 989999), r.pick(CARRIERS)))
    last = len(found)
    tally_rows = {}
    for row in found:
        if row["on"] < 0:
            have = tally_rows.setdefault(row["carrier"], [0, s.day(row["on"])])
            have[0] += row["pieces"]
    for carrier, (pieces, since) in sorted(tally_rows.items()):
        tally.execute("INSERT INTO tallies VALUES (?, ?, ?)", (carrier, pieces, since))
    tally.execute("INSERT INTO position VALUES ('tally', ?)", (last,))
    for day in range(FIRST_DAY, 0):
        s.log("damage-tally", "dt-1", s.at(day, "23:40") + r.between(300, 3000), "INFO", "count", "tally counted day=%s lines=%d" % (
            s.day(day), sum(row["on"] == day for row in found)))


def refunds_made(s, found):
    """The evening run of the refunds and its payments, and what it passes to the claims."""
    store, claims, number, r = (s.store(CO, "damage_refunds"), s.store(SW, "damage_claims"),
                                s.stream("refund ids").between(70000, 76000), s.stream("refund times"))
    for day in range(FIRST_DAY, 1):
        if weekday(day) in (1, 3):
            paid = [x for x in found if x["on"] < day and x.get("refund_state") == "open"]
            for row in paid:
                row["refund_state"], row["paid_on"] = "paid", day
            s.log("damage-refunds", "df-1", s.at(day, "06:00") + r.between(300, 3000), "INFO", "pay",
                  "refunds paid refunds=%d" % len(paid))
        if day == 0:
            break
        ms = s.at(day, "22:30") + r.between(300, 2000)
        for row in (x for x in found if x["on"] == day):
            number, ms = number + 1, ms + r.between(3, 30)
            row.update(refund="DF-%d" % number, refund_state="open", paid_on=None, run=day)
            tags = ["name"] if row["value"] != row["old_value"] else []
            s.log("damage-refunds", "df-1", ms, "INFO", "run", "refund made refund=%s report=%s order=%s cents=%d" % (
                row["refund"], row["id"], row["order"], row["old_value"]), *tags)
            claims.execute("INSERT INTO damages VALUES (?, ?, ?, ?, ?, ?, ?)", (
                row["id"], row["order"], row["carrier"], s.day(row["day"]), row["old_value"], row["said_in_time"], s.day(day)))
            s.log("damage-claims", "dc-1", ms + r.between(100, 900), "INFO", "feed",
                  "damage taken report=%s order=%s carrier=%s delivered=%s value=%d in_time=%d" % (
                      row["id"], row["order"], row["carrier"], s.day(row["day"]), row["old_value"], row["said_in_time"]),
                  *(tags + row["line_tags"]))
    hand = [x for x in found if x["value"] > x["old_value"] and x["paid_on"] is not None and x["on"] <= -3][1::3][:4]
    for row in found:
        if "refund" in row:
            store.execute("INSERT INTO refunds VALUES (?, ?, ?, ?, ?, ?, 'run')", (
                row["refund"], row["id"], row["old_value"], row["refund_state"], s.day(row["run"]),
                None if row["paid_on"] is None else s.day(row["paid_on"])))
    for row in hand:
        number += 1
        row["hand_paid"] = row["value"] - row["old_value"]
        store.execute("INSERT INTO refunds VALUES (?, ?, ?, 'paid', ?, ?, 'Sanne de Wit')", (
            "DF-%d" % number, row["id"], row["hand_paid"], s.day(-2), s.day(-2)))
    return hand


def claims_made(s, found):
    """The claims as the released code makes them, sends them and fills the limit, and what they should have been."""
    store, r = s.store(SW, "damage_claims"), s.stream("claim times")
    number, used, rows = s.stream("claim ids").between(30000, 34000), 0, []
    for carrier in CARRIERS:
        for from_day, table in ((-200, OLD_TERMS), (NEW_DAY, NEW_TERMS)):
            if carrier in table:
                cap, share, week = table[carrier]
                store.execute("INSERT INTO contracts VALUES (?, ?, ?, ?, ?)", (carrier, s.day(from_day), cap, share, week))
    # what is right: in the order of the reports, each week of a carrier up to its limit
    filled = {}
    for row in found:
        value = full(row["carrier"], row["day"], row["value"]) if row["in_time"] else 0
        limit = terms(row["carrier"], row["day"])[2]
        if limit is not None:
            week = (row["carrier"], monday(row["day"]))
            value = min(value, limit - filled.get(week, 0))
            filled[week] = filled.get(week, 0) + value
        row["right"] = value
    for day in range(FIRST_DAY + 1, 1):
        ms = s.at(day, "02:30") + r.between(300, 2000)
        for row in sorted((x for x in found if x["on"] < day and x["said_in_time"] and not x["claims"]), key=lambda x: x["id"]):
            cents = full_old = as_released(row["carrier"], row["day"], row["old_value"])
            cap, share, week = terms(row["carrier"], row["day"])
            if week is not None:
                cents = max(0, min(full_old, week - used))
                used += cents
            number, ms = number + 1, ms + r.between(3, 30)
            claim = {"id": "DC-%d" % number, "report": row, "cents": cents, "day": day, "sent": None, "who": "run", "ms": ms}
            row["claims"].append(claim)
            rows.append(claim)
        if weekday(day) == 0 and day < 0:
            out = [c for c in rows if c["sent"] is None]
            for claim in out:
                claim["sent"] = day
            when = s.at(day, "06:00") + r.between(300, 3000)
            if day > API_DAY:
                for n, carrier in enumerate(CARRIERS):
                    mine = [c["cents"] for c in out if c["report"]["carrier"] == carrier]
                    s.log("damage-claims", "dc-1", when + n * 40, "INFO", "send", "claims sent carrier=%s claims=%d cents=%d" % (
                        carrier, len(mine), sum(mine)))
            else:
                s.log("damage-claims", "dc-1", when, "INFO", "send", "claims sent claims=%d cents=%d" % (
                    len(out), sum(c["cents"] for c in out)))
    late = [x for x in found if x["late"] and x["on"] <= -3 and not x["claims"]][1::3][:3]
    for row in late:  # entered by the desk, at what the contract says
        number += 1
        claim = {"id": "DC-%d" % number, "report": row, "cents": row["right"], "day": -2, "sent": None, "who": "desk",
                 "ms": s.at(-2, "11:00") + r.between(0, HOUR)}
        row["claims"].append(claim)
        row["by_desk"] = True
        rows.append(claim)
    for claim in rows:
        row, cents = claim["report"], claim["cents"]
        cap, share, week = terms(row["carrier"], row["day"])
        wrong = []
        if claim["who"] == "run":
            if row["value"] != row["old_value"]:
                wrong.append("name")
            elif week is not None and cents != row["right"]:
                wrong.append("week")
            elif week is None and cents != row["right"] and not row["late"]:
                wrong.append("cap")
        claim["wrong"] = wrong
        store.execute("INSERT INTO claims VALUES (?, ?, ?, ?, ?, ?, ?, NULL, ?)", (
            claim["id"], row["id"], row["carrier"], cents, s.day(claim["day"]), "open" if claim["sent"] is None else "sent",
            None if claim["sent"] is None else s.day(claim["sent"]), claim["who"]))
        if claim["who"] == "run":
            s.log("damage-claims", "dc-1", claim["ms"], "INFO", "run", "claim made claim=%s report=%s carrier=%s value=%d cents=%d" % (
                claim["id"], row["id"], row["carrier"], row["old_value"], cents), *wrong)
    if used:
        store.execute("INSERT INTO used VALUES ('veldhof', ?)", (used,))
    return rows


def replies_in(s, claims):
    """The credit notes: typed in by the desk, and since PORTAL_DAY through the portal of the carriers."""
    store, number, r = s.store(SW, "damage_replies"), s.stream("credit ids").between(4000, 4800), s.stream("credits")
    free = [c for c in claims if c["sent"] is not None and c["cents"] >= 100 and c["who"] == "run" and not c["wrong"]]
    found, used = [], set()
    for day in range(FIRST_DAY + 4, 0):
        if weekday(day) == 6:
            continue
        for _ in range(r.between(3, 6)):
            open_ones = [c for c in free if c["sent"] < day and c["id"] not in used]
            if not open_ones:
                continue
            claim = r.pick(open_ones)
            used.add(claim["id"])
            number += 1
            via = "portal" if day >= PORTAL_DAY and r.chance(0.8) else "desk"
            off = claim["cents"] * r.pick((25, 50, 50, 100)) // 100
            found.append({"id": "CN-%d" % number, "claim": claim, "off": off, "cents": -off if via == "portal" else off,
                          "day": day, "via": via, "ms": s.at(day, "09:00") + r.between(0, 8 * HOUR)})
    for note in sorted(found, key=lambda n: n["ms"]):
        carrier = note["claim"]["report"]["carrier"]
        store.execute("INSERT INTO credits VALUES (?, ?, ?, ?, ?, ?, ?)", (
            note["id"], note["claim"]["id"], carrier, note["cents"], s.day(note["day"]), note["via"],
            r.pick(("packed badly by the hall", "damage seen at loading", "partly usable", "not all of it ours"))))
        s.log("damage-replies", "dp-1", note["ms"], "INFO", "intake", "credit taken credit=%s claim=%s carrier=%s cents=%d via=%s" % (
            note["id"], note["claim"]["id"], carrier, note["cents"], note["via"]), *(["sign"] if note["cents"] < 0 else []))
    return found


def books_kept(s, claims, notes):
    store, r = s.store(LS, "damage_books"), s.stream("books")
    number, entries, booked = s.stream("entry ids").between(610000, 640000), [], []

    def add(carrier, kind, ref, cents, day, ms, *tags):
        nonlocal number
        number += 1
        ident = "DE-%d" % number
        store.execute("INSERT INTO entries VALUES (?, ?, ?, ?, ?, ?, NULL)", (ident, carrier, kind, ref, cents, s.day(day)))
        s.mark(ident, *tags)
        entries.append((carrier, cents, day))
        booked.append((ident, bool(tags), ms))
        s.log("damage-books", "db-1", ms, "INFO", "book", "entry booked entry=%s kind=%s ref=%s carrier=%s cents=%d" % (
            ident, kind, ref, carrier, cents), *tags)

    for day in range(FIRST_DAY + 1, 1):
        ms = s.at(day, "03:10") + r.between(300, 2000)
        for claim in sorted((c for c in claims if c["cents"] and (c["day"] <= day if c["who"] == "run" else c["day"] < day)
                             and not c.get("booked")), key=lambda c: c["id"]):
            claim["booked"], ms = True, ms + r.between(3, 30)
            add(claim["report"]["carrier"], "claim", claim["id"], claim["cents"], day, ms, *claim["wrong"])
        for note in sorted((n for n in notes if n["day"] < day and not n.get("booked")), key=lambda n: n["id"]):
            note["booked"], ms = day, ms + r.between(3, 30)
            add(note["claim"]["report"]["carrier"], "credit", note["id"], -note["cents"], day, ms,
                *(["sign"] if note["cents"] < 0 else []))
        if weekday(day) == 0 and day < 0:
            for carrier in CARRIERS:
                cents = sum(c for name, c, d in entries if name == carrier and day - 7 <= d < day)
                ident = "ST-%s-%s" % (carrier, s.day(day - 7).replace("-", ""))
                store.execute("INSERT INTO statements VALUES (?, ?, ?, ?, ?)", (ident, carrier, s.day(day - 7), cents, s.day(day)))
                s.log("damage-books", "db-1", s.at(day, "07:00") + r.between(300, 9000), "INFO", "statement",
                      "statement sent statement=%s cents=%d" % (ident, cents))
    return booked


def cages_back(s):
    store, r = s.store(SW, "damage_cages"), s.stream("cages")
    for carrier in CARRIERS:
        for from_day, table in ((-200, OLD_TERMS), (NEW_DAY, NEW_TERMS)):
            if carrier in table:
                store.execute("INSERT INTO contracts VALUES (?, ?, ?, ?)", (carrier, s.day(from_day), table[carrier][0], table[carrier][1]))
    cage, number, charges = r.between(2000, 2600), r.between(8000, 8800), []
    for day in range(FIRST_DAY, 1):
        if weekday(day) != 6 and day < 0:
            for _ in range(r.between(2, 5)):
                cage += 1
                carrier, value = r.pick(CARRIERS), 100 * r.between(40, 120)
                store.execute("INSERT INTO cages VALUES (?, ?, ?, ?)", ("CG-%d" % cage, carrier, value, s.day(day)))
                charges.append({"cage": "CG-%d" % cage, "carrier": carrier, "value": value, "back": day, "sent": None, "made": None})
        ms = s.at(day, "02:40") + r.between(300, 2000)
        for charge in (c for c in charges if c["made"] is None and c["back"] < day):
            number, ms = number + 1, ms + r.between(3, 30)
            charge.update(made=day, id="RC-%d" % number, cents=as_released(charge["carrier"], charge["back"], charge["value"]))
            charge["off"] = charge["cents"] != full(charge["carrier"], charge["back"], charge["value"])
            s.log("damage-cages", "dg-1", ms, "INFO", "run", "cage charged charge=%s cage=%s carrier=%s value=%d cents=%d" % (
                charge["id"], charge["cage"], charge["carrier"], charge["value"], charge["cents"]), *(["cage"] if charge["off"] else []))
        if weekday(day) == 0 and day < 0:
            out = [c for c in charges if c["made"] is not None and c["sent"] is None]
            for charge in out:
                charge["sent"] = day
            s.log("damage-cages", "dg-1", s.at(day, "06:00") + r.between(300, 3000), "INFO", "send",
                  "cage invoice sent charges=%d" % len(out))
    for c in charges:
        if c["made"] is not None:
            store.execute("INSERT INTO charges VALUES (?, ?, ?, ?, ?, ?, ?, NULL)", (
                c["id"], c["cage"], c["carrier"], c["cents"], s.day(c["made"]), "open" if c["sent"] is None else "sent",
                None if c["sent"] is None else s.day(c["sent"])))
    return [c for c in charges if c["made"] is not None]


def background(s):
    hosts = (("dr-1", "damage-reports"), ("df-1", "damage-refunds"), ("dc-1", "damage-claims"), ("dp-1", "damage-replies"),
             ("dg-1", "damage-cages"), ("db-1", "damage-books"), ("dt-1", "damage-tally"))
    for day in range(-13, 1):
        r = s.stream("background", day)
        for host, job in hosts:
            for tick in range(0, 24 * 60, 10):
                s.log(job, host, s.at(day) + tick * 60000 + r.between(0, 2000), "INFO", "main", "alive queue=%d" % r.between(0, 4))
        for _ in range(r.between(5, 14)):
            s.log("damage-refunds", "df-1", s.at(day, "06:00") + r.between(0, 40000000), "WARN", "feed",
                  "order lines came late seconds=%d" % r.between(20, 400))
        for _ in range(r.between(3, 9)):
            s.log("damage-books", "db-1", s.at(day, "05:00") + r.between(0, 40000000), "WARN", "book",
                  "store is busy, asked again seconds=%d" % r.between(5, 60))


# -- the list of HB-2780 -----------------------------------------------------------------------------------------------

def complaints(s, found, notes):
    """[(text, fault or None)], each from the records and with one thing behind it at most."""
    credited = {n["claim"]["report"]["id"]: n for n in notes}
    used = set()

    def behind(x):
        names = set()
        if x["value"] != x["old_value"]:
            names.add("name")
        for claim in x["claims"]:
            names.update(claim["wrong"])
        if x["late"]:
            names.add("days")
        note = credited.get(x["id"])
        if note and note["cents"] < 0:
            names.add("sign")
        return names

    def pick(test, fault=None):
        row = next(x for x in found if x["id"] not in used and behind(x) == ({fault} if fault else set()) and test(x))
        used.add(row["id"])
        return row

    one = lambda x: x["claims"][0]["cents"] if x["claims"] else None
    on = lambda x: s.day(x["day"])
    paid = lambda x: x.get("refund_state") == "paid" and "hand_paid" not in x
    what = lambda x: "%d x %s" % (x["pieces"], x["name"])
    plain = lambda x: x["id"] not in credited and x["claims"] and x["claims"][0]["who"] == "run"
    lines = []
    row = pick(lambda x: paid(x) and x["old_value"] < x["value"], "name")
    lines.append(("Order %s: %s arrived in bad shape, he paid %s for that and got %s back." % (
        row["order"], what(row), euro(row["value"]), euro(row["old_value"])), "name"))
    row = pick(lambda x: plain(x) and x["carrier"] == "brandts" and x["value"] > 1200 and x["on"] <= -5, "cap")
    lines.append(("Brandts, order %s: goods of %s, we claim %s. Finance had a higher figure in mind." % (
        row["order"], euro(row["value"]), euro(one(row))), "cap"))
    row = pick(lambda x: plain(x) and x["carrier"] == "veldhof" and x["day"] >= -4 and one(x) == 0, "week")
    lines.append(("Veldhof, order %s, delivered %s, %s: the claim says 0.00." % (row["order"], on(row), what(row)), "week"))
    row = pick(lambda x: plain(x) and x["carrier"] == "veldhof" and NEW_DAY <= x["day"] < -4 and one(x) == 0 and x["source"] == "door")
    lines.append(("Veldhof, order %s, delivered %s, %s: the claim says 0.00 here as well." % (row["order"], on(row), what(row)), None))
    row = pick(lambda x: x["late"] and not x["claims"] and x["on"] < 0, "days")
    lines.append(("Order %s, delivered %s, reported in the app on %s. He has his money, nothing is claimed from %s." % (
        row["order"], on(row), s.day(row["on"]), row["carrier"].capitalize()), "days"))
    row = pick(lambda x: x["on"] - x["day"] == 3 and x["on"] < 0 and not x["claims"])
    lines.append(("Order %s, delivered %s, reported in the app on %s. Nothing is claimed from %s here either." % (
        row["order"], on(row), s.day(row["on"]), row["carrier"].capitalize()), None))
    row = pick(lambda x: x["id"] in credited and credited[x["id"]]["cents"] < 0, "sign")
    lines.append(("%s: they took %s off our claim for order %s, and their account with us went up." % (
        row["carrier"].capitalize(), euro(credited[row["id"]]["off"]), row["order"]), "sign"))
    row = pick(lambda x: x["id"] in credited and credited[x["id"]]["via"] == "desk" and credited[x["id"]]["day"] >= -16)
    lines.append(("%s ask why their account for order %s is lower than what we claimed." % (
        row["carrier"].capitalize(), row["order"]), None))
    row = pick(lambda x: x["on"] == -1 and x.get("refund_state") == "open")
    lines.append(("Order %s, reported %s, no money yet and he has asked twice." % (row["order"], s.day(row["on"])), None))
    row = pick(lambda x: paid(x) and x["old_value"] > x["value"], "name")
    lines.append(("Order %s: we gave back %s for %s, and the line he paid says %s a piece." % (
        row["order"], euro(row["old_value"]), what(row), euro(row["cents"])), "name"))
    row = pick(lambda x: plain(x) and x["carrier"] == "noordkade" and x["value"] > 1300, "cap")
    lines.append(("Noordkade, order %s: %s of goods, claim %s. Is that their new contract?" % (
        row["order"], euro(row["value"]), euro(one(row))), "cap"))
    row = pick(lambda x: x["pieces"] == 1 and x["of"] >= 2 and paid(x) and plain(x) and x["carrier"] == "terlinden"
               and not x["both"] and x["source"] == "door")
    lines.append(("Order %s, says %d of the %s were no good and got the money for one." % (row["order"], row["of"], row["name"]),
                  None))
    row = pick(lambda x: plain(x) and x["carrier"] == "brandts" and x["day"] >= NEW_DAY and 500 <= x["value"] <= 1000)
    lines.append(("Brandts, order %s: %s of goods and we only claim %s?" % (row["order"], euro(row["value"]), euro(one(row))), None))
    row = pick(lambda x: plain(x) and x["carrier"] == "veldhof" and x["day"] >= -4 and one(x) == 0, "week")
    lines.append(("Finance: Veldhof order %s of %s, %s of goods, nothing on their account." % (
        row["order"], on(row), euro(row["value"])), "week"))
    row = pick(lambda x: x["late"] and not x["claims"] and x["on"] < -1, "days")
    lines.append(("Order %s: he sent it in on the second day after the delivery, we paid him, the carrier was never asked." %
                  row["order"], "days"))
    row = pick(lambda x: x["on"] - x["day"] == 1 and x["source"] == "app" and plain(x) and x["carrier"] == "terlinden")
    lines.append(("Terlinden say order %s of %s was reported too late, as it came from the app a day after." % (
        row["order"], on(row)), None))
    row = pick(lambda x: plain(x) and x["carrier"] == "terlinden" and x["value"] > 3000 and x["source"] == "door")
    lines.append(("Terlinden, order %s: goods of %s, claim %s, not the lot." % (row["order"], euro(row["value"]), euro(one(row))),
                  None))
    row = pick(lambda x: x["id"] in credited and credited[x["id"]]["cents"] < 0 and x["carrier"] != lines_carrier(lines)
               and credited[x["id"]]["booked"] < -4, "sign")  # on a statement that went out
    lines.append(("Finance, order %s: the carrier sent a credit note and the statement charges them for it." % row["order"], "sign"))
    row = pick(lambda x: plain(x) and x["carrier"] == "brandts" and 1050 <= x["value"] and x["on"] <= -5
               and x["value"] * 60 // 100 < 1000, "cap")
    lines.append(("Order %s went with Brandts: the claim is %s and the contract lets them pay up to 10.00." % (
        row["order"], euro(one(row))), "cap"))
    row = pick(lambda x: x.get("refund_state") == "open" and x["old_value"] != x["value"], "name")
    lines.append(("Order %s, the app shows him %s coming back for %s. He paid another price." % (
        row["order"], euro(row["old_value"]), what(row)), "name"))
    return lines


def lines_carrier(lines):
    """The carrier of the first credit note in the list."""
    return next(text.split(":")[0].lower() for text, fault in lines if fault == "sign")


def tracker(s, lines, hand, late):
    listed = "\n".join("%d. %s" % (n, text) for n, (text, _) in enumerate(lines, 1))
    s.ticket(2780, "bug", "open", s.at(-3, "09:10"), "Damage: what people say",
             "Customers, finance and the carriers. I keep them in one list and add to it.\n\n" + listed,
             [("Joris Feenstra", s.at(-3, "11:00"),
               "The claim amounts went strange when the claims started to go by the carriers' API (damage-claims 1.2.0). Their "
               "side works the figures out its own way, I would look there."),
              ("Sanne de Wit", s.at(-2, "10:15"),
               "For me it all started with the photos (damage-reports 1.3.0). The app sends more now and something gets mixed up."),
              ("Sanne de Wit", s.at(-1, "16:30"), "20 now. Some may be as agreed, I can't tell. Whoever called wants to know what "
               "it was, so please say it for each.")], links=(2786, 2787, 2788))
    s.ticket(2781, "task", "done", s.on("2026-02-16T10:00"), "Claims: room for a share",
             "Sales talks about contracts where a carrier pays only part of the goods.",
             [("Sander Kuipers", s.on("2026-02-18T09:00"), "It is in. All four carriers pay the whole of it today, so the share "
               "is 100 everywhere and the cap is the only thing that cuts a claim.")])
    s.ticket(2782, "task", "done", s.at(-19, "10:30"), "Our own brand in the shop",
             "From %s we sell six things under our own label, on the shelf next to the brand, with the same names on the order "
             "as theirs: oat drink, granola, the jars. Cheaper, and customers like to try both." % s.day(OWN_DAY),
             [("Mirela Dobre", s.at(-12, "15:00"), "They have article numbers of their own, from whatever ranges were still free. The price list is loaded.")])
    s.ticket(2783, "task", "done", s.at(-18, "09:40"), "New contracts with Brandts, Noordkade and Veldhof",
             "For what is delivered from %s. Brandts pays 60 percent of the goods, Noordkade 80, in both cases a share of the "
             "goods and never more than the cap for one report (10.00 and 12.00). Veldhof keeps paying all of it up to 25.00 a "
             "report, and no more than 400.00 for what it delivered in one week, Monday to Sunday. Terlinden stays as it was. "
             "The caps of the others do not change." % s.day(NEW_DAY),
             [("Joris Feenstra", s.at(-17, "09:05"), "Brandts asked whether the share is taken per piece. It is not: it is a "
               "share of what the goods of a report are worth."),
              ("Sander Kuipers", s.at(-12, "17:10"), "The new terms are in the contracts tables, claims and cages.")])
    s.ticket(2784, "task", "done", s.at(-20, "11:00"), "Customers report from the app",
             "Not everything is seen at the door. From %s a customer can send it from the app, up to and including the second "
             "day after the delivery, as the carriers' contracts allow." % s.day(APP_DAY),
             [("Joris Feenstra", s.at(-16, "10:30"), "Support wants to know what happens after those two days. The customer "
               "can still send it and still gets his money; only the carrier is not asked."),
              ("Mirela Dobre", s.at(APP_DAY, "07:40"), "The button is live.")])
    s.ticket(2785, "task", "done", s.at(-17, "13:20"), "Credit notes through the carriers' portal",
             "From %s the carriers enter their credit notes in a portal, which hands them to us as they stand in their own "
             "books. The desk only types in what still comes by post." % s.day(PORTAL_DAY),
             [("Sanne de Wit", s.at(-14, "09:15"), "Do I still type in what comes by mail? Yes, I am told, as before: what the "
               "carrier will not pay."),
              ("Noor Haddou", s.at(PORTAL_DAY, "08:20"), "Connected. They arrive in damage-replies.")])
    s.ticket(2786, "task", "open", s.at(-6, "12:00"), "Broken roll cages and the new contracts",
             "Cage charges go by the same contracts. Purchasing puts them next to the claims at the quarter, so a cage that came "
             "back since the new terms has to show what the contract gives.", links=(2783,))
    s.ticket(2787, "task", "open", s.at(-5, "09:00"), "Damage figures for the quarter",
             "On %s I take the refunds, the claims, the cage charges and the accounts of the carriers out of the stores, as they "
             "stand then. Whatever a customer still has to get, or a carrier has to pay or not pay, ends up in the figures "
             "that way." % s.day(5))
    s.ticket(2788, "task", "done", s.at(-3, "14:00"), "Settled by hand what could not wait",
             "The loudest customers and two of finance's own.",
             [("Sanne de Wit", s.at(-2, "15:30"), "Paid the difference by hand on %s, and entered the claims for %s by hand. They "
               "are in the stores with my name or the desk's, please don't let them count twice." % (
                   ", ".join(row["id"] for row in hand), ", ".join(row["id"] for row in late)))])
    s.ticket(2789, "task", "done", s.on("2026-02-23T11:00"), "A limit a week in the claims",
             "A carrier asks for a limit a week in the next contract. The run should not add up all claims of a week for every "
             "report.",
             [("Noor Haddou", s.on("2026-02-23T14:20"), "For the books nothing changes: they take a claim as it is, also one of "
               "nothing, which gets no entry."),
              ("Sander Kuipers", s.on("2026-02-24T14:00"), "Merged. It keeps how much each carrier has had, one row each.")])


def releases(s):
    def out(job, repo, version, subject, by, staging, prod, *tags):
        s.deploy(job, "staging", s.at(staging, "14:00"), version, repo, subject, by)
        s.deploy(job, "prod", s.at(prod, "10:15"), version, repo, subject, by, *tags)

    out("damage-reports", CO, "1.0.0", "damage: take what the drivers report", "Mirela Dobre", -60, -59)
    out("damage-refunds", CO, "1.0.0", FIRST, "Mirela Dobre", -59, -58)
    out("damage-claims", SW, "1.0.0", "damage: claim it from the carrier", "Sander Kuipers", -57, -56)
    out("damage-replies", SW, "1.0.0", "damage: the replies of the carriers", "Sander Kuipers", -53, -52)
    out("damage-books", LS, "1.0.0", "damage: the accounts of the carriers", "Noor Haddou", -52, -51)
    out("damage-tally", LS, "1.0.0", "damage: pieces per carrier since the start", "Noor Haddou", -48, -47)
    out("damage-cages", SW, "1.0.0", "damage: roll cages that come back bent", "Sander Kuipers", -46, -45)
    out("damage-books", LS, "1.1.0", CREDITS, "Noor Haddou", -36, -35)
    out("damage-claims", SW, "1.1.0", LIMIT, "Sander Kuipers", -23, -22)
    out("damage-cages", SW, "1.1.0", CAGE_SHARE, "Sander Kuipers", -27, -26)
    out("damage-reports", CO, "1.2.0", APP, "Mirela Dobre", -10, APP_DAY)
    out("damage-claims", SW, "1.2.0", API, "Sander Kuipers", -12, API_DAY, "release-api")
    out("damage-reports", CO, "1.3.0", PHOTO, "Mirela Dobre", -6, PHOTO_DAY, "release-photo")
    for env, day in (("staging", APP_DAY - 2), ("prod", APP_DAY)):
        s.setting("damage-reports", env, s.at(day, "06:30"), "app_reports", True, "Mirela Dobre", "HB-2784")


def cleared(s, found, claims, notes, entries, charges):
    """Tags what clears each suspicion: harm from before its release, and right records and lines from after it."""
    wrong, right = [], []  # (id, when it was written)
    for row in found:
        named = row["value"] != row["old_value"]
        made = None if "run" not in row else s.at(row["run"], "22:30")
        if named or row["late"]:
            wrong.append((row["id"], row["at"]))
        else:
            right.append((row["id"], row["at"]))
        if made is not None:
            (wrong if named else right).append((row["refund"], made))
    for claim in claims:
        if claim["who"] != "run":
            continue
        if claim["wrong"]:
            wrong.append((claim["id"], claim["ms"]))
        elif claim["cents"] == claim["report"]["right"]:
            right.append((claim["id"], claim["ms"]))
    for note in notes:
        (wrong if note["cents"] < 0 else right).append((note["id"], note["ms"]))
    for ident, faulty, ms in entries:
        (wrong if faulty else right).append((ident, ms))
    wrong += [(c["id"], s.at(c["made"], "02:40")) for c in charges if c["off"]]
    moments = [(tag, s.at(day, "10:15")) for tag, day in (("api", API_DAY), ("photo", PHOTO_DAY))]
    for tag, moment in moments:
        for ident, ms in wrong:
            if ms < moment:
                s.mark(ident, "before-" + tag)
        for ident, ms in right:
            if ms > moment:
                s.mark(ident, "after-" + tag)

    # the log lines, by the same moments, and each line that shows something under a name of its own, for an answer that goes
    # by the log alone
    good = {ident for ident, _ in right}
    for lines in s._lines.values():
        for n, (ms, level, component, message, tags) in enumerate(lines):
            more = []
            for tag, moment in moments:
                if set(tags) & {"name", "cap", "week", "days", "sign", "cage"} and ms < moment:
                    more.append("before-" + tag)
                about = re.search(r"^(?:report taken report|claim made claim|refund made refund|entry booked entry)=(\S+)", message)
                if not tags and about and about.group(1) in good and ms > moment:
                    more.append("after-" + tag)
            tags += tuple(more)
            lines[n] = (ms, level, component, message, tags + tuple("log-" + tag for tag in tags))


def build(s):
    found = make_reports(s)
    take_reports(s, found)
    hand = refunds_made(s, found)
    claims = claims_made(s, found)
    notes = replies_in(s, claims)
    entries = books_kept(s, claims, notes)
    charges = cages_back(s)
    background(s)
    lines = complaints(s, found, notes)
    tracker(s, lines, hand, [x for x in found if x.get("by_desk")])
    releases(s)
    cleared(s, found, claims, notes, entries, charges)

    for row in found:
        if row["value"] != row["old_value"]:
            s.mark(row["id"], "name")
            if "refund" in row:
                s.mark(row["refund"], "name")
        if row["late"]:
            s.mark(row["id"], "days")
    for claim in claims:
        s.mark(claim["id"], *claim["wrong"])
    for note in notes:
        if note["cents"] < 0:
            s.mark(note["id"], "sign")
    doubled = [x for x in found if x["on"] >= -13]
    s.sheet("articles", "report,article\n" + "".join("%s,%s\n" % (x["id"], x["article"]) for x in doubled))

    def days(first, run):
        return tuple(dict.fromkeys((s.day(first), s.day(run))))

    named = [x for x in found if x["value"] != x["old_value"]]
    capped = [c for c in claims if "cap" in c["wrong"]]
    cut = [c for c in claims if "week" in c["wrong"]]
    late = [x for x in found if x["late"]]
    turned = [n for n in notes if n["cents"] < 0]
    s.fault("name", (CO, FIRST, [_REFUND]), days(min(x["on"] for x in named), min(x["on"] for x in named)), ("name",))
    s.fault("cap", (SW, SHARE, [_CLAIM]), days(min(c["report"]["day"] for c in capped), min(c["day"] for c in capped)), ("cap",))
    s.fault("week", (SW, LIMIT, [_CLAIM]), days(min(c["report"]["day"] for c in cut), min(c["day"] for c in cut)), ("week",))
    s.fault("days", (CO, APP, [_INTAKE]), days(min(x["on"] for x in late), min(x["on"] for x in late) + 1), ("days",))
    s.fault("sign", (LS, CREDITS, [_BOOK]), days(min(n["day"] for n in turned), min(n["booked"] for n in turned if n.get("booked"))),
            ("sign",))
    s.lead("api", "claims go by the carriers' API, release 1.2.0 of damage-claims", r"\bapi\b|damage-claims 1\.2\.0",
           ["before-api", "after-api"])
    s.lead("photo", "photos with a report, release 1.3.0 of damage-reports", r"photo|damage-reports 1\.3\.0",
           ["before-photo", "after-photo"])
    s.neighbour(SW, CAGE_SHARE)
    for number, (_, behind) in enumerate(lines, 1):
        s.report(number, behind)


_OLD_TERMS_DAY = "the day the old contracts are written down from, years of nothing wrong"
_TALLY = "a line of the running count, which is right"

NOT_SINCE = {
    "name": {
        -200: _OLD_TERMS_DAY, -20: _TALLY,
        -9: "a claim and its entry written after the first wrong refund",
        -8: "a wrong refund was paid, two days after the first one was made",
        -4: "the claims went to the carriers, days after the first wrong one",
        -3: "a roll cage, no part of the refunds",
    },
    "cap": {
        -200: _OLD_TERMS_DAY, -20: _TALLY, -18: _TALLY,
        -4: "the claims went to the carriers, days after the first wrong one",
    },
    "week": {-200: _OLD_TERMS_DAY, -20: _TALLY, -18: _TALLY},
    "days": {
        -200: _OLD_TERMS_DAY, -20: _TALLY,
        -8: "the day of a delivery, on which nothing was judged yet: the report two days later was judged wrongly",
    },
    "sign": {-200: _OLD_TERMS_DAY, -20: _TALLY},
}


_REC = "../records"


def _ask(store, sql):
    return 'sqlite3 -list %s/%s.db "%s"' % (_REC, store, sql)


def _by(repo, path, subject, name):
    """The two steps from a file to the commit that brought its fault: which commits touched it, and what the one did."""
    return [("git -C %s log --format='%%h %%s' -- %s" % (repo, path), r"^(?P<%s>\w+) %s" % (name, subject)),
            ("git -C %s show {%s}" % (repo, name), r"^\+")]


_R, _C, _G = "checkout-api/damage_refunds", "settlement-worker/damage_claims", "settlement-worker/damage_cages"
_REP, _SAID, _B = "checkout-api/damage_reports", "settlement-worker/damage_replies", "ledger-service/damage_books"

TRAIL = [
    ("../bin/tkt show HB-2780", r"(?s)linked: (?P<cages>HB-\d+), (?P<figures>HB-\d+), (?P<hand>HB-\d+).*^1\. Order "
     r"(?P<one>TR\d+).*^2\. Brandts, order (?P<two>TR\d+).*^3\. Veldhof, order (?P<three>TR\d+).*^5\. Order (?P<five>TR\d+)"
     r".*^7\. [^\n]*order (?P<seven>TR\d+)"),
    ("../bin/tkt show {cages}", r"same contracts"),
    ("../bin/tkt show {figures}", r"as they\s+stand"),
    ("../bin/tkt show {hand}", r"by hand"),
    ("../bin/tkt search label brand", r"(?P<brand>HB-\d+)"),
    ("../bin/tkt show {brand}", r"same names"),
    ("cat ../checkout-api/docs/damage_refunds.md", r"## Putting a refund right"),
    (_ask(_R, "SELECT name, article, cents FROM lines WHERE order_no = '{one}'"), r"(?m)^(?P<name>[\w-]+)\|A-"),
    (_ask(_R, "SELECT f.id, f.cents, r.day FROM refunds f JOIN reports r ON r.id = f.report WHERE r.order_no = '{one}'"),
     r"^DF-\d+\|\d+\|[\d-]+"),
    ("../bin/logs damage-refunds --grep {one}", r"article=(?P<article>A-\d+)")]
TRAIL += _by("../checkout-api", "checkout_api/damage_refunds/run.py", FIRST, "refunds") + [
    ("../bin/tkt search contracts Brandts percent", r"(?P<terms>HB-\d+)"),
    ("../bin/tkt show {terms}", r"never more than the cap"),
    ("cat docs/damage_claims.md", r"Monday to Sunday"),
    (_ask(_C, "SELECT report, carrier, delivered_day, value_cents FROM damages WHERE order_no = '{two}'"),
     r"^(?P<second>DR-\d+)\|(?P<carrier>\w+)\|(?P<came>[\d-]+)\|"),
    (_ask(_C, "SELECT cap_cents, share_pct FROM contracts WHERE carrier = '{carrier}' AND from_day <= '{came}' ORDER BY "
          "from_day DESC LIMIT 1"), r"^\d+\|60"),
    (_ask(_C, "SELECT cents FROM claims WHERE report = '{second}'"), r"^\d+")]
TRAIL += _by(".", "settlement_worker/damage_claims/run.py", SHARE, "share") + [
    (_ask(_C, "SELECT report FROM damages WHERE order_no = '{three}'"), r"^(?P<third>DR-\d+)"),
    (_ask(_C, "SELECT cents FROM claims WHERE report = '{third}'"), r"^0$"),
    (_ask(_C, "SELECT carrier, cents FROM used"), r"^veldhof\|")]
TRAIL += _by(".", "settlement_worker/damage_claims/run.py", LIMIT, "limit") + [
    ("cat settlement_worker/damage_cages/run.py", r"share_pct"),
    (_ask(_G, "SELECT COUNT(*) FROM charges"), r"^\d"),
    ("../bin/tkt search app customers second day", r"(?P<app>HB-\d+)"),
    ("../bin/tkt show {app}", r"second\s+day"),
    (_ask(_REP, "SELECT id, delivered_at, at, in_time FROM reports WHERE order_no = '{five}'"), r"^DR-\d+\|.*\|0$"),
    ("../bin/deploys show damage-reports prod", r"1\.2\.0")]
TRAIL += _by("../checkout-api", "checkout_api/damage_reports/intake.py", APP, "app_commit") + [
    ("../bin/tkt search credit notes portal", r"(?P<portal>HB-\d+)"),
    ("../bin/tkt show {portal}", r"their own\s+books"),
    (_ask(_C, "SELECT c.id FROM claims c JOIN damages d USING (report) WHERE d.order_no = '{seven}'"), r"^(?P<claim>DC-\d+)"),
    (_ask(_SAID, "SELECT id, cents, via FROM credits WHERE claim = '{claim}'"), r"^(?P<note>CN-\d+)\|-\d+\|portal"),
    (_ask(_B, "SELECT id, kind, cents FROM entries WHERE ref = '{note}'"), r"^(?P<entry>DE-\d+)\|credit\|\d+"),
    ("../bin/logs damage-books --grep {entry}", r"kind=credit"),
    ("cat ../ledger-service/docs/damage_books.md", r"## Putting an entry right")]
TRAIL += _by("../ledger-service", "ledger_service/damage_books/book.py", CREDITS, "credits") + [
    ("cat ../ledger-service/docs/damage_tally.md", r"never set back")]
