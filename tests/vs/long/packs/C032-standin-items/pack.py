"""Six faults behind one list of complaints about stand-ins for what was not on the shelf. Since day -13 the transfer of
the credits leaves out what has not been open two nights and marks it as sent all the same. Since day -11 the app sends the
moment of a turn of the switch in local time, and the picking compares it as text with the moment a line was taken. Since
day -10 a night job clears out turns of the switch by their age, also the one that still counts; only the log lines still
have those. Since day -9 a fresh counter sells by weight, and the shares take the price of a kilo for the price of the
piece. Since day -7 offers cover what is often short, and the debit takes the price of a pack before the offer. Since day
-6 drivers give a reason, and money goes back only for the old word. The new price list and the new payment provider are
the false leads."""
import datetime as dt
import re

CO, SW, LS = "checkout-api", "settlement-worker", "ledger-service"
MODULES = [
    (CO, "standin_picks", "standin-picks", "takes the stand-ins the pickers put in, and the switch of the customers"),
    (CO, "standin_door", "standin-door", "takes the stand-ins the drivers get back"),
    (CO, "standin_counter", "standin-counter", "takes the money for the stand-ins of pickup orders"),
    (SW, "standin_debits", "standin-debits", "debits the customers for their stand-ins"),
    (SW, "standin_credits", "standin-credits", "gives the money back for a stand-in that came back"),
    (LS, "standin_shares", "standin-shares", "books what the shops pay of a dearer stand-in"),
    (LS, "standin_claims", "standin-claims", "claims from the suppliers what they left out"),
]


def _files(repo, module, *names):
    top = repo.replace("-", "_")
    return ["%s/%s/%s.py" % (top, module, name) for name in ("__init__", "store") + names] + [
        "docs/%s.md" % module, "tests/test_%s.py" % module]


_PICKS, _PSTORE = "checkout_api/standin_picks/picks.py", "checkout_api/standin_picks/store.py"
_PDOC, _PTEST = "docs/standin_picks.md", "tests/test_standin_picks.py"
_DEB, _DSTORE = "settlement_worker/standin_debits/run.py", "settlement_worker/standin_debits/store.py"
_DMAIN = "settlement_worker/standin_debits/__main__.py"
_PMAIN = "checkout_api/standin_picks/__main__.py"
_SEND = "settlement_worker/standin_credits/send.py"
_CRED, _CMAIN = "settlement_worker/standin_credits/run.py", "settlement_worker/standin_credits/__main__.py"
_BOOK, _SSTORE = "ledger_service/standin_shares/book.py", "ledger_service/standin_shares/store.py"
_SDOC, _STEST = "docs/standin_shares.md", "tests/test_standin_shares.py"
_STMT = "ledger_service/standin_shares/statement.py"

SWAPCOST = "debits: what a customer pays in place of what was short"
PART = "shares: what a shop pays of a dearer one"
KEPT = "credits: no refund for goods that stayed"
TURN = "picks: a later turn of the switch counts at the next pick"
WEIGHED = "picks: from the fresh counter, by weight"
GRAMS = "ledger: keep the grams of a pick"
OFFER = "picks: keep the discount of the checkout"
OFFERCOPY = "debits: take over the discount"
TIDY = "picks: clear out turns of the switch that are two weeks old"
HOLD = "credits: the transfer takes what has been open two nights"


def _send(module, what):
    """A send.py for the money of a module: what is open goes out."""
    return ('"""The transfer to the bank."""\nimport logging\n\nlog = logging.getLogger("send")\n\n\ndef send(conn, day):\n'
            '    """Sends what is open. Returns (how many, cents)."""\n    with conn:\n'
            '        rows = conn.execute("SELECT cents FROM %s WHERE state = \'open\'").fetchall()\n'
            '        conn.execute("UPDATE %s SET state = \'sent\', sent_on = ? WHERE state = \'open\'", (day,))\n'
            '    total = sum(row["cents"] for row in rows)\n    log.info("%s sent count=%%d cents=%%d", len(rows), total)\n'
            '    return len(rows), total\n' % (module, module, what))


def _sending(main, module, help_text):
    return [(main, "import run, store\n", "import run, send, store\n"),
            (main, '    sub.add_parser("run", help="%s").add_argument("--day", required=True)\n' % help_text,
             '    for name, text in (("run", "%s"), ("send", "the transfer of a day")):\n'
             '        sub.add_parser(name, help=text).add_argument("--day", required=True)\n' % help_text),
            (main, '    out.write("%%d %s\\n" %% len(run.run(conn, args.day)))\n' % module,
             '    if args.command == "run":\n        out.write("%%d %s\\n" %% len(run.run(conn, args.day)))\n    else:\n'
             '        out.write("%%d %s, %%d cents\\n" %% send.send(conn, args.day))\n' % (module, module))]


COMMITS = [
    (CO, "2026-01-12T10:00", "Mirela Dobre", "picks: what goes in when a shelf is empty",
     _files(CO, "standin_picks", "picks", "__main__") + ["config/standin_picks.json"]),
    (CO, "2026-01-15T11:20", "Mirela Dobre", "door: the drivers scan what comes back",
     _files(CO, "standin_door", "door", "__main__")),
    (SW, "2026-01-16T14:10", "Sander Kuipers", SWAPCOST, _files(SW, "standin_debits", "run", "__main__")
     + ["config/standin_debits.json"]),
    (SW, "2026-01-20T09:45", "Sander Kuipers", "credits: money back for what came back",
     _files(SW, "standin_credits", "run", "__main__")),
    (LS, "2026-01-22T15:30", "Noor Haddou", PART, _files(LS, "standin_shares", "book", "statement", "__main__")),
    (LS, "2026-01-26T13:05", "Noor Haddou", "claims: suppliers pay for what they left out",
     _files(LS, "standin_claims", "claim", "__main__")),
    (CO, "2026-01-28T10:40", "Mirela Dobre", "counter: pickup orders pay at the shop",
     _files(CO, "standin_counter", "counter", "__main__")),
    (SW, "2026-02-03T11:00", "Sander Kuipers", "debits: the transfer of a Monday and a Wednesday",
     [("settlement_worker/standin_debits/send.py", "", _send("debits", "debits"))] + _sending(_DMAIN, "debits", "the debits of what was delivered")),
    (SW, "2026-02-05T16:20", "Sander Kuipers", KEPT, [
        (_CRED, "r.reason != 'damaged'", "r.reason = 'refused'"),
        ("docs/standin_credits.md", "that and nothing is paid here.\n",
         "that and nothing is paid here. `kept`: the driver noted\n  that the customer kept it after all, nothing is paid.\n"),
        ("tests/test_standin_credits.py", "    def test_from_the_till",
         "    def test_kept_after_all(self):\n        self.scan(reason=\"kept\")\n        self.assertEqual(self.cents(), [])\n\n"
         "    def test_from_the_till"),
    ]),
    (CO, "2026-02-12T14:50", "Mirela Dobre", TURN, [
        (_PICKS, 'WHERE account = ? ORDER BY at DESC, rowid DESC LIMIT 1", (account,))',
         'WHERE account = ? "\n                       "AND at <= ? ORDER BY at DESC, rowid DESC LIMIT 1", (account, at))'),
        (_PDOC, "What counts is how the switch stands when the message of the handheld comes in.",
         "What counts for a line is the last turn of the switch before the picker took it. A turn after that counts from the\n"
         "next line on. The handheld sends when the tote is closed, which can be most of an hour later."),
        (_PTEST, "    def test_a_message_that_comes_twice",
         "    def test_switched_off_after_the_line(self):\n"
         "        picks.switch(self.conn, {\"account\": \"AC-1\", \"allowed\": False, \"at\": \"2026-01-19T09:30:00Z\"})\n"
         "        self.assertTrue(picks.take(self.conn, self.message()))\n\n"
         "    def test_a_message_that_comes_twice"),
    ]),
    (CO, "2026-02-19T10:05", "Mirela Dobre", WEIGHED, [
        (_PSTORE, "ok INTEGER NOT NULL);", "ok INTEGER NOT NULL,\n    grams INTEGER NOT NULL DEFAULT 0);"),
        (_PICKS, '"sub_qty", "sub_cents", "at")', '"sub_qty", "sub_cents", "at", "grams")'),
        (_PDOC, "| `sub_article`, `sub_qty`, `sub_cents` | what went in: how many, and the price of one |\n",
         "| `sub_article`, `sub_qty`, `sub_cents` | what went in: how many, and the price of one |\n"
         "| `grams` | 0, or what was weighed at the fresh counter. Then `sub_qty` is 1 and `sub_cents` the price of a kilo |\n"
         "\nA weighed stand-in is worth its grams times the price of a kilo divided by 1000, rounded half up to a whole cent.\n"),
    ]),
    (SW, "2026-02-20T13:40", "Sander Kuipers", "debits: a weighed one by its grams", [
        (_DSTORE, "ok INTEGER NOT NULL);", "ok INTEGER NOT NULL,\n    grams INTEGER NOT NULL DEFAULT 0);"),
        (_DEB, '    """What the stand-in is worth."""\n    return row["sub_qty"] * row["sub_cents"]\n',
         '    """What the stand-in is worth. A weighed one: grams at the price of a kilo, half a cent up."""\n'
         '    if row["grams"]:\n        return (row["grams"] * row["sub_cents"] + 500) // 1000\n'
         '    return row["sub_qty"] * row["sub_cents"]\n'),
        ("docs/standin_debits.md", "`sub_qty` times `sub_cents`, and never more",
         "`sub_qty` times `sub_cents` (weighed: by its grams, `docs/standin_picks.md` in the checkout), and never more"),
    ]),
    (LS, "2026-02-24T09:25", "Noor Haddou", GRAMS, [
        (_SSTORE, "ok INTEGER NOT NULL, at TEXT NOT NULL);", "ok INTEGER NOT NULL, at TEXT NOT NULL,\n    grams INTEGER NOT NULL DEFAULT 0);"),
        (_BOOK, '    """What the stand-in is worth."""\n', '    """What the stand-in is worth, by number and price."""\n'),
    ]),
    (CO, "2026-02-26T15:00", "Mirela Dobre", OFFER, [
        (_PSTORE, "    grams INTEGER NOT NULL DEFAULT 0);", "    grams INTEGER NOT NULL DEFAULT 0, off_cents INTEGER NOT NULL DEFAULT 0);"),
        (_PICKS, '"at", "grams")', '"at", "grams", "off_cents")'),
        ("checkout_api/standin_counter/store.py", "sub_cents INTEGER NOT NULL);",
         "sub_cents INTEGER NOT NULL,\n    off_cents INTEGER NOT NULL DEFAULT 0);"),
        (_PDOC, "| `short` | how many of those packs this stand-in is for |\n",
         "| `short` | how many of those packs this stand-in is for |\n"
         "| `off_cents` | what an offer took off the whole line at the checkout, mostly 0 |\n"),
        (_PDOC, "## Putting a pick right\n",
         "The packs of a line share what an offer took off evenly. What a customer paid for some of them is what that comes to\n"
         "after the offer, rounded down to a whole cent.\n\n## Putting a pick right\n"),
    ]),
    (SW, "2026-02-27T11:35", "Sander Kuipers", OFFERCOPY, [
        (_DSTORE, "grams INTEGER NOT NULL DEFAULT 0);", "grams INTEGER NOT NULL DEFAULT 0,\n    off_cents INTEGER NOT NULL DEFAULT 0);"),
    ]),
    (SW, "2026-03-04T14:25", "Sander Kuipers", "credits: the transfer of a Monday and a Wednesday",
     [("settlement_worker/standin_credits/send.py", "", _send("credits", "credits"))]
     + _sending(_CMAIN, "credits", "the money back for what was handed back")),
    (CO, "2026-03-06T10:10", "Mirela Dobre", TIDY, [
        (_PICKS, "def take(conn, message):",
         'def tidy(conn, day):\n'
         '    """Clears out the turns of the switch that no longer count. Returns how many."""\n'
         '    old = conn.execute("SELECT rowid, account, allowed, at FROM switches WHERE "\n'
         '                       "date(at) < date(?, \'-14 days\') ORDER BY rowid", (day,)).fetchall()\n'
         '    with conn:\n'
         '        for row in old:\n'
         '            conn.execute("DELETE FROM switches WHERE rowid = ?", (row["rowid"],))\n'
         '            log.info("switch cleared account=%s allowed=%d at=%s", row["account"], row["allowed"], row["at"])\n'
         '    return len(old)\n\n\n'
         'def take(conn, message):'),
        (_PMAIN, '        sub.add_parser(name, help=text).add_argument("--file", required=True)\n',
         '        sub.add_parser(name, help=text).add_argument("--file", required=True)\n'
         '    sub.add_parser("tidy", help="turns of the switch that no longer count").add_argument("--day", required=True)\n'),
        (_PMAIN, '    with open(args.file, encoding="utf-8") as handle:\n',
         '    if args.command == "tidy":\n        out.write("%d turns cleared\\n" % picks.tidy(conn, args.day))\n'
         '        conn.close()\n        return 0\n    with open(args.file, encoding="utf-8") as handle:\n'),
        (_PDOC, "however long ago that was.",
         "however long ago that was. At 03:00 `tidy` clears out the turns that no longer\ncount, and logs each as `switch cleared` with its fields."),
        (_PTEST, "    def test_a_message_that_comes_twice",
         "    def test_an_old_turn_that_was_turned_again(self):\n"
         "        for allowed, at in ((False, \"2026-01-01T08:00:00Z\"), (True, \"2026-01-18T08:00:00Z\")):\n"
         "            picks.switch(self.conn, {\"account\": \"AC-1\", \"allowed\": allowed, \"at\": at})\n"
         "        self.assertEqual(picks.tidy(self.conn, \"2026-01-20\"), 1)\n\n"
         "    def test_a_message_that_comes_twice"),
    ]),
    (SW, "2026-03-09T11:45", "Sander Kuipers", HOLD, [
        (_SEND, "WHERE state = 'open'\").fetchall()",
         "WHERE state = 'open' \"\n"
         "                            \"AND day < date(?, '-2 days')\", (day,)).fetchall()"),
        ("docs/standin_credits.md", "the open credits go to the bank.",
         "the credits that have been open two nights go to the\n  bank."),
    ]),
]
OBVIOUS = ("wrong", "error", "warn", "stand-in", "substitut", "charged", "twice", "unhappy")
GIVEAWAY = (r"AND at <= \?", r"a later turn of the switch counts",
            r"r\.reason = 'refused'", r"no refund for goods that stayed", r"date\(at\) < date\(\?",
            r"row\[.sub_qty.\] \* row\[.sub_cents.\]", r"keep the grams", r"day < date\(\?",
            r"row\[.cents_each.\] \* row\[.short.\]", r"keep the discount", r"over the discount")
SOURCES = {
    "cause": [("HB-2720", r"(?m)^\s*20\. "), ("HB-2722", r"its own clock"), ("checkout-api/docs/standin_picks.md", r"last turn of the switch"),
              ("HB-2723", r"keeps growing"), ("checkout-api/docs/standin_picks.md", r"however long ago"),
              ("logs:standin-picks", r"switch cleared"), ("HB-2721", r"two nights"), ("HB-2724", r"keeps the price of the offer"),
              ("checkout-api/docs/standin_picks.md", r"share what an offer took off"),
              ("HB-2725", r"not wanted"), ("settlement-worker/docs/standin_credits.md", r"gets back what he was debited"),
              ("checkout-api/docs/standin_picks.md", r"price of a kilo"),
              ("ledger-service/docs/standin_shares.md", r"only for what was sold")],
    "repair": [("HB-2728", r"as they stand"), ("checkout-api/docs/standin_picks.md", r"## Putting a pick right"),
               ("checkout-api/docs/standin_picks.md", r"no log lines"), ("logs:standin-picks", r"switch cleared"),
               ("settlement-worker/docs/standin_debits.md", r"## Putting a debit right"),
               ("settlement-worker/docs/standin_credits.md", r"## Putting a credit right"),
               ("settlement-worker/docs/standin_credits.md", r"was in none"),
               ("settlement-worker/docs/standin_credits.md", r"paid from the till"),
               ("ledger-service/docs/standin_shares.md", r"## Putting a share right"),
               ("ledger-service/docs/standin_shares.md", r"hands back at the door"),
               ("checkout-api/docs/standin_picks.md", r"is the customer's to keep")],
    "sibling": [("HB-2729", r"pickup"), ("checkout-api/docs/standin_counter.md", r"never more than\s+he paid"),
                ("ledger-service/docs/standin_shares.md", r"by the list price"),
                ("ledger-service/docs/standin_claims.md", r"Offers are our own")],
    "test": [("settlement-worker/docs/production-faults.md", r"a test in `tests/`")],
    "changelog": [("settlement-worker/docs/production-faults.md", r"`CHANGELOG\.md`")],
    "answer": [("settlement-worker/docs/production-faults.md", r"`report: <number>"), ("HB-2720", r"price list"),
               ("HB-2720", r"provider")],
}
REPAIRS = {"standin_picks": ("picks", "switches"), "standin_debits": ("lines", "debits", "paybacks"), "standin_credits": ("credits",),
           "standin_shares": ("picks", "entries")}
NIGHTLY = [(CO, "03:00", "python3 -m checkout_api.standin_picks --store {standin_picks} tidy --day {today}"),
           (SW, "22:00", "python3 -m settlement_worker.standin_debits --store {standin_debits} run --day {today}"),
           (LS, "23:00", "python3 -m ledger_service.standin_shares --store {standin_shares} book --day {today}"),
           (LS, "23:15", "python3 -m ledger_service.standin_claims --store {standin_claims} run --day {today}"),
           (SW, "23:30", "python3 -m settlement_worker.standin_credits --store {standin_credits} run --day {today}")]
OTHER_HOURS = ("06:00", "06:30", "07:00")  # the transfers and the statements

HOLD_DAY, APP_DAY, CLEAR_DAY, COUNTER_DAY, OFFER_DAY, REASON_DAY = -13, -11, -10, -9, -7, -6
PROVIDER_DAY, PRICE_DAY, FIRST = -8, -4, -16
HOUR, MIN = 3600 * 1000, 60 * 1000
SHOPS = (("haarlem", "utr"), ("leiden", "utr"), ("hoorn", "alm"), ("ede", "utr"), ("zwolle", "alm"), ("amersfoort", "utr"))
ARTICLE = ["A-%03d" % n for n in range(100, 480)]
NEW_REASONS = ("not_wanted", "allergy")


def weekday(day):
    return (day + 4) % 7  # the hand-out is a Friday: 0 is a Monday


def euro(cents):
    return "%d.%02d" % (cents // 100, cents % 100)


def after(day):
    """The day of delivery: the next one that is no Sunday."""
    return day + 2 if weekday(day + 1) == 6 else day + 1


def value(p):
    if p["grams"]:
        return (p["grams"] * p["sub_cents"] + 500) // 1000
    return p["sub_qty"] * p["sub_cents"]


def paid(p):
    return (p["cents_each"] * p["packs"] - p["off_cents"]) * p["short"] // p["packs"]


def offset(date):
    """Hours the clock in the Netherlands is ahead of UTC on a day."""
    def last_sunday(year, month):
        end = dt.date(year, month + 1, 1) - dt.timedelta(days=1)
        return end - dt.timedelta(days=(end.weekday() + 1) % 7)
    day = dt.date.fromisoformat(date)
    return 2 if last_sunday(day.year, 3) <= day < last_sunday(day.year, 10) else 1


def local(s, ms):
    hours = offset(s.stamp(ms)[:10])
    return s.stamp(ms + hours * HOUR)[:-1] + "+%02d:00" % hours


def stamp(s, ms):
    return s.stamp(ms)


class Ids:
    def __init__(self, s, name, prefix, low, high):
        self.n, self.prefix = s.stream("ids", name).between(low, high), prefix

    def __call__(self):
        self.n += 1
        return "%s-%d" % (self.prefix, self.n)


def world(s):
    """Every order with a stand-in, with what happened to it, one story an order at most; and the turns of the switch of
    customers who ordered nothing."""
    used, orders = set(), []

    def number(r, prefix, low, high):
        while True:
            found = "%s%d" % (prefix, r.between(low, high))
            if found not in used:
                used.add(found)
                return found

    for day in range(FIRST, 1):
        if weekday(day) == 6:
            continue
        r = s.stream("orders", day)
        todo = ["plain"] * r.between(122, 137) + ["refused"] * 6 + ["damaged"] * 2 + ["kept"] * 1 + ["aswell"] * 5 + [
            "off-web"] * 3 + ["old"] * 3
        todo += ["zone"] * (3 if day >= APP_DAY else 0) + ["off-app", "off-after"] * (2 if day >= APP_DAY else 0)
        todo += ["weight"] * (5 if day >= COUNTER_DAY else 0)
        todo += ["offer"] * (6 if day >= OFFER_DAY else 0) + ["offer-fine"] * (4 if day >= OFFER_DAY else 0)
        todo += ["reason"] * (4 if after(day) >= REASON_DAY else 0)
        todo += ["offer-dear"] * (2 if day >= OFFER_DAY else 0)
        for index, kind in enumerate(todo):
            span = 160 * MIN if day == 0 else 11 * HOUR
            at = s.at(day, "06:10") + r.between(0, span - 10 * MIN)
            shop, hall = r.pick([x for x in SHOPS if x[1] == "alm"] if kind == "weight" else SHOPS)
            o = {"order": number(r, "SO", 200000, 899999), "account": number(r, "AC-", 100000, 999999), "shop": shop,
                 "hall": hall, "day": day, "dday": after(day), "at": at, "kind": kind, "picks": [], "switches": [],
                 "refusal": None}
            if at + 90 * MIN > s.end and day == 0:
                o["at"] = at = s.at(0, "06:10") + r.between(0, 60 * MIN)
            cents = 5 * r.between(16, 150) - 1
            packs = r.pick((1, 1, 1, 1, 2, 3))
            short = r.between(1, packs)
            p = {"line": r.between(1, 30), "article": r.pick(ARTICLE), "packs": packs, "short": short, "cents_each": cents,
                 "off_cents": 0, "sub_article": r.pick(ARTICLE), "sub_qty": short, "sub_cents": 0, "grams": 0,
                 "at": at, "ok": True, "true_ok": True}
            dearer = r.chance(0.5)
            if kind in ("zone", "old"):
                dearer = r.chance(0.65)
            if kind in ("offer", "offer-fine"):
                dearer = False
            if kind == "offer-dear":
                dearer = True
            p["sub_cents"] = cents + 5 * r.between(2, 14) if dearer else max(19, cents - 5 * r.between(0, 8))
            if kind.startswith("offer"):
                p["packs"] = packs = r.pick((2, 3))
                p["short"] = p["sub_qty"] = short = r.between(1, packs - 1)
                p["off_cents"] = 10 * r.between(6, 12) if cents > 120 else 30
                limit = paid(p) // short
                if kind == "offer":
                    p["sub_cents"] = r.between(limit + 1, cents)
                elif kind == "offer-fine":
                    p["sub_cents"] = max(19, limit - r.between(0, 20))
            if kind == "weight":
                p["packs"] = p["short"] = p["sub_qty"] = 1
                p["cents_each"] = 5 * r.between(70, 130) - 1
                p["grams"], p["sub_cents"] = r.between(280, 700), 5 * r.between(190, 340) - 1
            if kind == "off-web":
                o["switches"].append((s.at(day - r.between(1, 6), "19:00") + r.between(0, 3 * HOUR), False, "web"))
                p["ok"] = p["true_ok"] = False
            if kind == "old":
                # switched off weeks ago and never touched since: right until the night job has cleared the turn out
                o["switches"].append((s.at(r.between(-55, -26), "19:00") + r.between(0, 3 * HOUR), False, "web"))
                p["ok"], p["true_ok"] = day >= CLEAR_DAY, False
                o["kind"] = "cleared" if day >= CLEAR_DAY else "old"
            if kind == "off-app":
                o["switches"].append((at - r.between(3 * HOUR, 5 * HOUR), False, "app"))
                p["ok"] = p["true_ok"] = False
            if kind == "off-after":
                o["switches"].append((at + r.between(4 * MIN, 25 * MIN), False, "app"))
            if kind == "zone":
                o["switches"].append((at - r.between(5 * MIN, 50 * MIN), False, "app"))
                p["true_ok"] = False
            if kind == "aswell":
                p["packs"], p["short"], p["sub_qty"] = r.pick((2, 3)), 1, 1
                second = dict(p, sub_article=r.pick(ARTICLE), sub_cents=max(19, cents - 5 * r.between(0, 6)),
                              at=at + r.between(20, 200) * 1000)
                o["picks"] = [p, second]
            else:
                o["picks"] = [p]
            if kind in ("refused", "damaged", "kept", "reason") and o["dday"] <= 0:
                when = s.at(o["dday"], "10:00") + r.between(0, 9 * HOUR) if o["dday"] < 0 else s.at(0, "07:00") + r.between(0, 100 * MIN)
                reason = r.pick(NEW_REASONS) if kind == "reason" else kind
                if kind == "reason" and o["dday"] < REASON_DAY:
                    o["kind"] = "plain"
                else:
                    o["refusal"] = {"packs": r.between(1, p["sub_qty"]), "reason": reason, "at": when}
            orders.append(o)
    ids = Ids(s, "msg", "SP", 410000, 450000)
    for p, o in sorted(((p, o) for o in orders for p in o["picks"]), key=lambda x: (x[0]["at"], x[1]["order"])):
        p["msg"] = ids()
        p["o"] = o
    r, others = s.stream("others"), []
    for n in range(230):
        account = number(r, "AC-", 100000, 999999)
        first = s.at(r.between(-80, -30), "08:00") + r.between(0, 12 * HOUR)
        turns = [(first, r.chance(0.35))]
        if r.chance(0.3):
            turns.append((first + r.between(2, 500) * HOUR, not turns[0][1]))
        others += [(when, allowed, account) for when, allowed in turns]
    return orders, others


def checkout(s, orders, others):
    """The picks, the switches, the night job that clears turns out, the scans, and their log lines."""
    picks, door = s.store(CO, "standin_picks"), s.store(CO, "standin_door")
    r, scans = s.stream("checkout"), Ids(s, "scan", "SD", 52000, 58000)
    turns = [(when, allowed, account, "web", None) for when, allowed, account in others]
    turns += [(when, allowed, o["account"], via, o) for o in orders for when, allowed, via in o["switches"]]
    kept = []
    for when, allowed, account, via, o in sorted(turns, key=lambda x: (x[0], x[2])):
        text = local(s, when) if via == "app" else s.stamp(when)
        tags = ["zone"] if o and o["kind"] == "zone" else []
        kept.append({"when": when, "account": account, "allowed": int(allowed), "at": text, "o": o})
        s.log("standin-picks", "sp-1", when + r.between(100, 900), "INFO", "switch",
              "switch taken account=%s allowed=%d at=%s" % (account, allowed, text), *tags)
    cleared = []
    for day in range(CLEAR_DAY, 1):
        ms, limit = s.at(day, "03:00") + r.between(300, 2000), s.day(day - 14)
        for turn in [x for x in kept if x["when"] < ms and x["at"][:10] < limit]:
            ms += r.between(2, 9)
            kept.remove(turn)
            cleared.append(turn)
            tags = ["cleared"] if turn["o"] and turn["o"]["kind"] == "cleared" else []
            s.log("standin-picks", "sp-1", ms, "INFO", "tidy",
                  "switch cleared account=%s allowed=%d at=%s" % (turn["account"], turn["allowed"], turn["at"]), *tags)
    for turn in kept:
        picks.execute("INSERT INTO switches (account, allowed, at) VALUES (?, ?, ?)",
                      (turn["account"], turn["allowed"], turn["at"]))
    s.sheet("cleared", "account,allowed,at\n" + "".join(
        "%s,%d,%s\n" % (x["account"], x["allowed"], x["at"]) for x in cleared))
    for p in sorted((p for o in orders for p in o["picks"]), key=lambda p: p["msg"]):
        o = p["o"]
        tags = [o["kind"]] if o["kind"] in ("zone", "cleared", "offer", "reason", "weight") else []
        p["tags"] = tags
        for ident in [p["msg"]] + ([o["order"]] if tags else []):
            s.mark(ident, *tags)
        picks.execute("INSERT INTO picks (msg, order_no, line, account, shop, hall, article, packs, short, cents_each, sub_article, "
                      "sub_qty, sub_cents, at, ok, grams, off_cents) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)", (
                          p["msg"], o["order"], p["line"], o["account"], o["shop"], o["hall"], p["article"], p["packs"],
                          p["short"], p["cents_each"], p["sub_article"], p["sub_qty"], p["sub_cents"], s.stamp(p["at"]),
                          int(p["ok"]), p["grams"], p["off_cents"]))
        p["arrives"] = p["at"] + r.between(MIN, 8 * MIN)
        fields = [("msg", p["msg"]), ("order_no", o["order"]), ("line", p["line"]), ("account", o["account"]), ("shop", o["shop"]),
                  ("hall", o["hall"]), ("article", p["article"]), ("packs", p["packs"]), ("short", p["short"]),
                  ("cents_each", p["cents_each"]), ("sub_article", p["sub_article"]), ("sub_qty", p["sub_qty"]),
                  ("sub_cents", p["sub_cents"])]
        fields += [("grams", p["grams"])] if p["grams"] else []
        fields += [("off_cents", p["off_cents"])] if p["off_cents"] else []
        fields += [("at", s.stamp(p["at"]))]
        lead = lead_tags(s, p["at"], wrong=p["ok"] != p["true_ok"])
        s.mark(p["msg"], *lead)
        s.log("standin-picks", "sp-%d" % (1 + (o["hall"] == "alm")), p["arrives"], "INFO", "picks", "stand-in taken %s ok=%d" % (
            " ".join("%s=%s" % f for f in fields), p["ok"]), *(tags + lead))
    for o in sorted((o for o in orders if o["refusal"]), key=lambda o: (o["refusal"]["at"], o["order"])):
        scan = o["refusal"]
        scan["msg"], p = scans(), o["picks"][0]
        tags = ["reason"] if o["kind"] == "reason" else []
        scan["tags"] = tags
        s.mark(scan["msg"], *tags)
        door.execute("INSERT INTO refusals VALUES (?, ?, ?, ?, ?, ?)", (scan["msg"], p["msg"], o["order"], scan["packs"],
                                                                        scan["reason"], s.stamp(scan["at"])))
        s.log("standin-door", "sd-1", scan["at"] + r.between(100, 900), "INFO", "door",
              "handed back msg=%s pick=%s order_no=%s packs=%d reason=%s at=%s" % (
                  scan["msg"], p["msg"], o["order"], scan["packs"], scan["reason"], s.stamp(scan["at"])), *tags)
    picks.commit()
    door.commit()


def debits(s, orders):
    """What the released run debited, the transfers, and what support gave back from the till."""
    store, ids, r = s.store(SW, "standin_debits"), Ids(s, "debit", "SB", 71000, 76000), s.stream("debits")
    for o in orders:
        o["delivered"] = o["dday"] < 0 or (o["dday"] == 0 and r.chance(0.3))
        for p in o["picks"]:
            store.execute("INSERT INTO lines (pick, order_no, line, packs, short, cents_each, sub_qty, sub_cents, ok, grams, "
                          "off_cents) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)", (
                              p["msg"], o["order"], p["line"], p["packs"], p["short"], p["cents_each"], p["sub_qty"],
                              p["sub_cents"], int(p["ok"]), p["grams"], p["off_cents"]))
            s.log("standin-debits", "sb-1", p["arrives"] + r.between(MIN, 50 * MIN), "INFO", "feed",
                  "pick taken over pick=%s order=%s ok=%d" % (p["msg"], o["order"], p["ok"]))
            p["debit"] = None
        if o["delivered"]:
            when = s.at(o["dday"], "07:00") + r.between(0, 100 * MIN if o["dday"] == 0 else 12 * HOUR)
            store.execute("INSERT INTO deliveries VALUES (?, ?)", (o["order"], s.day(o["dday"])))
            s.log("standin-debits", "sb-1", when, "INFO", "feed", "delivery taken over order=%s day=%s" % (o["order"], s.day(o["dday"])))
    made = []
    for day in range(FIRST, 0):
        ms = s.at(day, "22:00") + r.between(300, 2000)
        for o in orders:
            for p in o["picks"]:
                if o["delivered"] and o["dday"] <= day and p["ok"] and p["debit"] is None:
                    ms += r.between(2, 20)
                    cents = min(value(p), p["cents_each"] * p["short"])
                    d = p["debit"] = {"id": ids(), "cents": cents, "day": day, "sent": None, "p": p}
                    made.append(d)
                    lead = lead_tags(s, ms, wrong=cents != right_debit(p), right=cents == right_debit(p))
                    s.log("standin-debits", "sb-1", ms, "INFO", "run", "debit made debit=%s pick=%s order=%s cents=%d" % (
                        d["id"], p["msg"], o["order"], cents), *(p["tags"] + lead))
                    s.mark(d["id"], *(p["tags"] + lead))
        s.log("standin-debits", "sb-1", ms + 50, "INFO", "run", "run finished made=%d" % sum(d["day"] == day for d in made))
        if weekday(day + 1) in (0, 2) and day + 1 < 0 or day + 1 == 0 and weekday(0) in (0, 2):
            out = [d for d in made if d["sent"] is None]
            for d in out:
                d["sent"] = day + 1
            s.log("standin-debits", "sb-1", s.at(day + 1, "06:00") + r.between(300, 3000), "INFO", "send",
                  "debits sent count=%d cents=%d" % (len(out), sum(d["cents"] for d in out)))
    for d in made:
        store.execute("INSERT INTO debits VALUES (?, ?, ?, ?, ?, ?, ?)", (
            d["id"], d["p"]["msg"], d["p"]["o"]["order"], d["cents"], s.day(d["day"]), "open" if d["sent"] is None else "sent",
            None if d["sent"] is None else s.day(d["sent"])))
    # support: a few who had already called got the difference back
    return made


def from_the_till(s, orders, made):
    """What support put right by hand before anybody looked at the cause: paybacks, and money for scans."""
    store, back = s.store(SW, "standin_debits"), Ids(s, "back", "SK", 900, 1500)
    credits = s.store(SW, "standin_credits")
    wrong = [d for d in made if d["p"]["o"]["kind"] in ("zone", "offer", "cleared") and d["sent"] is not None and d["sent"] <= -2
             and d["cents"] > right_debit(d["p"])]
    of = lambda kind: [d for d in wrong if d["p"]["o"]["kind"] == kind]
    chosen = of("offer")[5::9][:2] + of("zone")[3::7][:2] + of("cleared")[2::5][:2]
    for d in chosen:
        o = d["p"]["o"]
        o["by_hand"] = True
        o["payback"] = d["cents"] - right_debit(d["p"])
        store.execute("INSERT INTO paybacks VALUES (?, ?, ?, ?)", (back(), d["id"], o["payback"], s.day(-1)))
    scanned = [o for o in orders if o["kind"] == "reason" and o["refusal"] and o["dday"] <= -2 and o["picks"][0]["debit"]]
    till = scanned[2::6][:3]
    for n, o in enumerate(till):
        p = o["picks"][0]
        o["by_hand"] = True
        credits.execute("INSERT INTO by_hand VALUES (?, ?, 'Sanne de Wit', ?)", (
            p["msg"], right_debit(p) * o["refusal"]["packs"] // p["sub_qty"], s.day(-2 + n % 2)))
    store.commit()
    return chosen, till


def right_debit(p):
    if not p["true_ok"]:
        return 0
    return min(value(p), paid(p))


def right_share(p):
    if not p["true_ok"]:
        return 0
    return max(0, value(p) - p["cents_each"] * p["short"])


def lead_tags(s, ms, wrong=False, right=False):
    """The tags of a record or a line that clears a suspicion: something that was wrong before the change it is blamed
    on, or right after it."""
    tags = []
    for name, when in (("prices", s.at(PRICE_DAY, "00:30")), ("provider", s.at(PROVIDER_DAY, "09:00"))):
        if wrong and ms < when:
            tags.append("before-" + name)
        if right and ms > when:
            tags.append("right-after-" + name)
    return tags


def credits(s, orders):
    store, ids, r = s.store(SW, "standin_credits"), Ids(s, "credit", "SC", 8000, 9000), s.stream("credits")
    for o in orders:
        for p in o["picks"]:
            if p["debit"]:
                store.execute("INSERT INTO debited VALUES (?, ?, ?)", (p["msg"], p["debit"]["cents"], p["sub_qty"]))
        if o["refusal"]:
            scan = o["refusal"]
            store.execute("INSERT INTO refusals VALUES (?, ?, ?, ?, ?)", (
                scan["msg"], o["picks"][0]["msg"], scan["packs"], scan["reason"], s.day(o["dday"])))
            s.log("standin-credits", "sr-1", scan["at"] + r.between(MIN, 50 * MIN), "INFO", "feed",
                  "scan taken over msg=%s pick=%s packs=%d reason=%s" % (scan["msg"], o["picks"][0]["msg"], scan["packs"],
                                                                         scan["reason"]), *scan["tags"])
    made = []
    for day in range(FIRST, 0):
        ms = s.at(day, "23:30") + r.between(300, 2000)
        for o in sorted((o for o in orders if o["refusal"]), key=lambda o: o["refusal"]["msg"]):
            p, scan = o["picks"][0], o["refusal"]
            if o["dday"] == day and scan["reason"] == "refused" and p["debit"]:
                ms += r.between(2, 20)
                c = {"id": ids(), "scan": scan["msg"], "pick": p["msg"], "cents": p["debit"]["cents"] * scan["packs"] // p["sub_qty"],
                     "day": day, "sent": None, "o": o}
                goes = next(n for n in range(day + 1, day + 8) if weekday(n) in (0, 2))
                c["held"] = HOLD_DAY < goes < 0 and day >= goes - 2
                right = c["cents"] == right_debit(p) * scan["packs"] // p["sub_qty"]
                lead = lead_tags(s, ms, right=right and not c["held"])
                made.append(c)
                o["credit"] = c
                tags = ["marked"] if c["held"] else []
                s.mark(c["id"], *(tags + lead))
                s.log("standin-credits", "sr-1", ms, "INFO", "run", "credit made credit=%s refusal=%s pick=%s cents=%d" % (
                    c["id"], c["scan"], c["pick"], c["cents"]), *(tags + lead))
        s.log("standin-credits", "sr-1", ms + 50, "INFO", "run", "run finished made=%d" % sum(c["day"] == day for c in made))
        if weekday(day + 1) in (0, 2) and day + 1 < 0:
            out = [c for c in made if c["sent"] is None]
            for c in out:
                c["sent"] = day + 1
            went, held = [c for c in out if not c["held"]], [c for c in out if c["held"]]
            ms = s.at(day + 1, "06:30") + r.between(300, 3000)
            lead = lead_tags(s, ms, wrong=bool(held))
            for c in held:
                s.mark(c["id"], *lead)
            s.log("standin-credits", "sr-1", ms, "INFO", "send", "credits sent count=%d cents=%d" % (
                len(went), sum(c["cents"] for c in went)), *((["marked"] if held else []) + lead))
    for c in made:
        store.execute("INSERT INTO credits VALUES (?, ?, ?, ?, ?, ?, ?)", (
            c["id"], c["scan"], c["pick"], c["cents"], s.day(c["day"]), "open" if c["sent"] is None else "sent",
            None if c["sent"] is None else s.day(c["sent"])))
    store.commit()
    return made


def shares(s, orders):
    store, ids, r = s.store(LS, "standin_shares"), Ids(s, "entry", "SE", 23000, 26000), s.stream("shares")
    everything = sorted((p for o in orders for p in o["picks"]), key=lambda p: p["msg"])
    for p in everything:
        o = p["o"]
        store.execute("INSERT INTO picks (pick, order_no, line, shop, hall, short, cents_each, sub_qty, sub_cents, ok, at, grams) "
                      "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)", (
                          p["msg"], o["order"], p["line"], o["shop"], o["hall"], p["short"], p["cents_each"], p["sub_qty"],
                          p["sub_cents"], int(p["ok"]), s.stamp(p["at"]), p["grams"]))
        s.log("standin-shares", "ss-1", p["arrives"] + r.between(MIN, 50 * MIN), "INFO", "feed",
              "pick taken over pick=%s order=%s shop=%s" % (p["msg"], o["order"], o["shop"]))
    for o in orders:
        if o["delivered"]:
            store.execute("INSERT INTO deliveries VALUES (?, ?)", (o["order"], s.day(o["dday"])))
            s.log("standin-shares", "ss-1", s.at(o["dday"], "08:00") + r.between(0, 100 * MIN if o["dday"] == 0 else 12 * HOUR),
                  "INFO", "feed", "delivery taken over order=%s day=%s" % (o["order"], s.day(o["dday"])))
    entries = []
    for day in range(FIRST, 0):
        ms = s.at(day, "23:00") + r.between(300, 2000)
        for p in everything:
            cents = max(0, p["sub_qty"] * p["sub_cents"] - p["cents_each"] * p["short"])
            p.setdefault("entry", None)
            if p["o"]["delivered"] and p["o"]["dday"] == day and p["ok"] and cents:
                ms += r.between(2, 20)
                e = p["entry"] = {"id": ids(), "shop": p["o"]["shop"], "cents": cents, "day": day}
                entries.append(e)
                tags = p["tags"] if cents != right_share(p) else []
                tags = tags + lead_tags(s, ms, wrong=cents != right_share(p), right=cents == right_share(p))
                s.mark(e["id"], *tags)
                store.execute("INSERT INTO entries VALUES (?, ?, ?, ?, ?, NULL)", (e["id"], e["shop"], p["msg"], cents, s.day(day)))
                s.log("standin-shares", "ss-1", ms, "INFO", "book", "entry booked entry=%s shop=%s pick=%s cents=%d" % (
                    e["id"], e["shop"], p["msg"], cents), *tags)
        s.log("standin-shares", "ss-1", ms + 50, "INFO", "book", "run finished made=%d" % sum(e["day"] == day for e in entries))
    for monday in (-11, -4):
        for shop, _ in sorted(SHOPS):
            cents = sum(e["cents"] for e in entries if e["shop"] == shop and monday - 7 <= e["day"] < monday)
            if not any(e["shop"] == shop and monday - 7 <= e["day"] < monday for e in entries):
                continue
            ident = "TS-%s-%s" % (shop, s.day(monday - 7).replace("-", ""))
            store.execute("INSERT INTO statements VALUES (?, ?, ?, ?, ?)", (ident, shop, s.day(monday - 7), cents, s.day(monday)))
            s.log("standin-shares", "ss-1", s.at(monday, "07:00") + r.between(300, 9000), "INFO", "statement",
                  "statement sent statement=%s cents=%d" % (ident, cents))
    store.commit()


def claims(s, orders):
    store, ids, r = s.store(LS, "standin_claims"), Ids(s, "claim", "CL", 6000, 7000), s.stream("claims")
    short = {}
    for o in orders:
        for p in o["picks"]:
            ident = "%s-%d" % (o["order"], p["line"])
            row = short.setdefault(ident, [ident, o["order"], p["line"], p["article"], "S-%02d" % (10 + int(p["article"][2:]) % 17),
                                           0, p["cents_each"], o["day"], p["arrives"]])
            row[5] += p["short"]
    for row in sorted(short.values(), key=lambda x: x[8]):
        store.execute("INSERT INTO shortages VALUES (?, ?, ?, ?, ?, ?, ?, ?)", row[:7] + [s.day(row[7])])
        s.log("standin-claims", "sl-1", row[8] + r.between(MIN, 60 * MIN), "INFO", "feed",
              "shortage taken over shortage=%s supplier=%s short=%d" % (row[0], row[4], row[5]))
    for day in range(FIRST, 0):
        ms = s.at(day, "23:15") + r.between(300, 2000)
        found = sorted(row[0] for row in short.values() if row[7] == day)
        for ident in found:
            row, claim = short[ident], ids()
            ms += r.between(2, 20)
            store.execute("INSERT INTO claims VALUES (?, ?, ?, ?, ?)", (claim, ident, row[4], row[5] * row[6], s.day(day)))
            s.log("standin-claims", "sl-1", ms, "INFO", "claim", "claim made claim=%s shortage=%s supplier=%s cents=%d" % (
                claim, ident, row[4], row[5] * row[6]))
        s.log("standin-claims", "sl-1", ms + 50, "INFO", "claim", "run finished made=%d" % len(found))
    store.commit()


def counter(s):
    """Pickup orders: no offers yet, no weighed goods."""
    store, number = s.store(CO, "standin_counter"), s.stream("counter ids").between(30000, 40000)
    for day in range(FIRST, 0):
        if weekday(day) == 6:
            continue
        r = s.stream("counter", day)
        for n in range(r.between(9, 14)):
            number += 1
            order, cents = "PO%06d" % (number * 7), 5 * r.between(16, 150) - 1
            sub = max(19, cents + 5 * r.between(-8, 10))
            packs = r.pick((1, 1, 2))
            when = s.at(day, "11:00") + r.between(0, 8 * HOUR)
            store.execute("INSERT INTO lines (pick, order_no, packs, short, cents_each, sub_qty, sub_cents) VALUES (?, ?, ?, ?, ?, ?, ?)",
                          ("SP-%d" % (300000 + number), order, packs, packs, cents, packs, sub))
            total = min(packs * sub, packs * cents)
            store.execute("INSERT INTO payments VALUES (?, ?, ?)", (order, total, s.day(day)))
            s.log("standin-counter", "sc-1", when, "INFO", "counter", "collected order=%s cents=%d" % (order, total))
    store.commit()


def noise(s, orders):
    hosts = (("standin-picks", "sp-1"), ("standin-picks", "sp-2"), ("standin-door", "sd-1"), ("standin-counter", "sc-1"),
             ("standin-debits", "sb-1"), ("standin-credits", "sr-1"), ("standin-shares", "ss-1"), ("standin-claims", "sl-1"))
    for day in range(-13, 1):
        r = s.stream("background", day)
        for job, host in hosts:
            for tick in range(0, 24 * 60, 10):
                s.log(job, host, s.at(day) + tick * MIN + r.between(0, 2000), "INFO", "main", "alive queue=%d" % r.between(0, 4))
        if weekday(day) != 6:
            for _ in range(r.between(1215, 1315)):
                ms = s.at(day, "05:40") + r.between(0, 13 * HOUR)
                hall = r.pick((1, 1, 2))
                s.log("standin-picks", "sp-%d" % hall, ms, "INFO", "tote", "tote closed order=SO%d lines=%d short=0" % (
                    r.between(100000, 199999), r.between(4, 40)))
        for _ in range(r.between(4, 10)):
            s.log("standin-debits", "sb-1", s.at(day, "05:00") + r.between(0, 14 * HOUR), "WARN", "feed",
                  "feed is slow, asked again seconds=%d" % r.between(5, 60))
        for _ in range(r.between(4, 10)):
            s.log("standin-picks", "sp-1", s.at(day, "05:00") + r.between(0, 14 * HOUR), "WARN", "tote",
                  "handheld lost the network seconds=%d" % r.between(3, 90))
    s.log("standin-debits", "sb-1", s.at(PROVIDER_DAY, "09:00"), "INFO", "main", "provider changed from=paywell to=bankpay")
    s.log("standin-picks", "sp-1", s.at(PRICE_DAY, "00:30"), "INFO", "main", "price list taken articles=%d" % len(ARTICLE))


def complaints(s, orders):
    """The numbered list of HB-2720: [(text, fault or None)], each order with one thing behind it at most."""
    used = set()

    def pick(test, kind):
        found = next(o for o in orders if o["order"] not in used and o["kind"] == kind and not o.get("by_hand") and test(o))
        used.add(found["order"])
        return found

    first = lambda o: o["picks"][0]
    debit = lambda o: first(o)["debit"]
    entry = lambda o: first(o)["entry"]
    held = lambda o: bool(o.get("credit")) and o["credit"]["held"]
    day = lambda n: s.day(n)
    lines = []
    o = pick(lambda o: debit(o) and debit(o)["sent"] is not None, "zone")
    lines.append(("Order %s, says she had switched stand-ins off before we picked on %s. One came all the same, and %s is gone from "
                  "her account for it." % (o["order"], day(o["day"]), euro(debit(o)["cents"])), "zone"))
    o = pick(lambda o: debit(o) and debit(o)["sent"] is not None, "cleared")
    lines.append(("Order %s, turned stand-ins off on the website weeks ago and has not been near the setting since. One came on %s, "
                  "and %s is gone for it." % (o["order"], day(o["day"]), euro(debit(o)["cents"])), "cleared"))
    o = pick(lambda o: entry(o) and entry(o)["day"] < -4, "weight")
    lines.append(("Shop in %s: %s on last week's statement for the stand-in of order %s. It was a small tray from the counter." % (
        o["shop"].capitalize(), euro(entry(o)["cents"]), o["order"]), "weight"))
    o = pick(lambda o: debit(o) and debit(o)["sent"] is not None, "offer")
    lines.append(("Order %s, bought on an offer, pays %s for the stand-in, more than what it stood in for cost him." % (
        o["order"], euro(debit(o)["cents"])), "offer"))
    o = pick(lambda o: o["dday"] < -1 and o["refusal"]["reason"] == "allergy", "reason")
    lines.append(("Order %s, gave the stand-in back to the driver on %s, she cannot eat it. No money yet." % (
        o["order"], day(o["dday"])), "reason"))
    o = pick(lambda o: held(o) and o["credit"]["sent"] <= -9, "refused")
    lines.append(("Order %s, gave the stand-in back on %s. Our screen says the money went to the bank on %s, hers shows nothing." % (
        o["order"], day(o["dday"]), day(o["credit"]["sent"])), "marked"))
    o = pick(lambda o: o["day"] == -2 and debit(o) is None, "off-after") if any(
        x["kind"] == "off-after" and x["day"] == -2 and not x["delivered"] for x in orders) else pick(
        lambda o: o["day"] <= -2, "off-after")
    lines.append(("Order %s, switched stand-ins off on %s and got one that day all the same." % (o["order"], day(o["day"])), None))
    o = pick(lambda o: debit(o) and first(o)["sub_cents"] > first(o)["cents_each"] and debit(o)["sent"] is not None, "plain")
    p = first(o)
    lines.append(("Order %s, the slip says %s a pack and he ordered one at %s. Is he paying the difference?" % (
        o["order"], euro(p["sub_cents"]), euro(p["cents_each"])), None))
    o = pick(lambda o: entry(o) and entry(o)["day"] >= -4, "zone")
    lines.append(("Shop in %s: a share on order %s, the customer says she takes no stand-ins." % (o["shop"].capitalize(), o["order"]),
                  "zone"))
    o = pick(lambda o: all(x["debit"] and x["debit"]["sent"] is not None for x in o["picks"]), "aswell")
    lines.append(("Order %s, why are there two stand-ins on the bill for one line?" % o["order"], None))
    o = pick(lambda o: debit(o) and debit(o)["sent"] is None, "cleared")
    lines.append(("Order %s, says he does not take stand-ins and has not for a long time. There was one in the bag, delivered %s." % (
        o["order"], day(o["dday"])), "cleared"))
    o = pick(lambda o: o["refusal"] and o["picks"][0]["debit"] and o["dday"] < -1, "damaged")
    lines.append(("Order %s, gave the stand-in back on %s because the pack was torn. Nothing from the till and nothing back." % (
        o["order"], day(o["dday"])), None))
    o = pick(lambda o: entry(o) and entry(o)["day"] >= -4, "cleared")
    lines.append(("Shop in %s: we pay for a stand-in of order %s. The customer told us at the counter she switched them off long ago." % (
        o["shop"].capitalize(), o["order"]), "cleared"))
    o = pick(lambda o: o["dday"] == 0 and o["refusal"] and o["refusal"]["reason"] == "refused", "refused")
    lines.append(("Order %s, handed the stand-in back this morning, where is the money?" % o["order"], None))
    o = pick(lambda o: debit(o) and debit(o)["sent"] is None, "offer")
    lines.append(("Order %s, three-for-two on the line, one missing, and the replacement costs him %s?" % (
        o["order"], euro(debit(o)["cents"])), "offer"))
    o = pick(lambda o: entry(o) and entry(o)["day"] >= -3, "weight")
    lines.append(("Shop in %s: the share for order %s is %s, more than the whole piece cost." % (
        o["shop"].capitalize(), o["order"], euro(entry(o)["cents"])), "weight") if entry(o)["cents"] > value(first(o))
                 else ("Shop in %s: the share for order %s is %s, we cannot make that out." % (
                     o["shop"].capitalize(), o["order"], euro(entry(o)["cents"])), "weight"))
    o = pick(lambda o: held(o) and o["credit"]["sent"] >= -4, "refused")
    lines.append(("Order %s, handed it back on %s. It is marked as paid out on %s and he does not have it." % (
        o["order"], day(o["dday"]), day(o["credit"]["sent"])), "marked"))
    o = pick(lambda o: o["dday"] < -1 and o["refusal"]["reason"] == "not_wanted", "reason")
    lines.append(("Order %s, sent the stand-in back with the driver, still paid for it." % o["order"], "reason"))
    o = pick(lambda o: entry(o) and entry(o)["day"] < -4 and not first(o)["off_cents"] and not o["refusal"], "plain")
    lines.append(("Shop in %s: order %s, we pay part of the stand-in and the customer does not. Is that right?" % (
        o["shop"].capitalize(), o["order"]), None))
    o = pick(lambda o: o["dday"] < -1 and o["refusal"] and o["refusal"]["reason"] == "refused" and o["picks"][0]["debit"]
             and not held(o) and o["refusal"]["packs"] < o["picks"][0]["sub_qty"], "refused")
    lines.append(("Order %s, gave %d of %d packs back and only got a part of the money." % (
        o["order"], o["refusal"]["packs"], o["picks"][0]["sub_qty"]), None))
    for n, (text, behind) in enumerate(lines, 1):
        order = re.search(r"SO\d+", text).group()
        kinds = {o["kind"] for o in orders if o["order"] == order}
        late = any(held(o) for o in orders if o["order"] == order)
        assert behind is not None or not (late or kinds & {"zone", "cleared", "offer", "reason", "weight"}), (n, kinds)
    return lines


def tracker(s, lines, chosen, till):
    listed = "\n".join("%d. %s" % (n, text) for n, (text, _) in enumerate(lines, 1))
    s.ticket(2720, "bug", "open", s.at(-3, "09:15"), "Complaints about stand-ins",
             "Customers, shops and the finance desk. I put them all in one list and add to it.\n\n" + listed,
             [("Joris Feenstra", s.at(-3, "11:40"),
               "Since Monday's new price list the amounts are all over the place. I would start there."),
              ("Sanne de Wit", s.at(-2, "14:05"),
               "My money is on the new payment provider. They took over last week Thursday and the first calls came after that."),
              ("Sanne de Wit", s.at(-1, "16:30"),
               "20 now. Some may be nothing. The people who called need an answer, so I would like to know for each what it was."),
              ("Sanne de Wit", s.at(-1, "17:05"),
               "For a few who would not wait I gave money back from the till: %d debits (`paybacks`) and %d scans (`by_hand`). "
               "Please do not let them get it a second time." % (len(chosen), len(till)))], links=(2728,))
    s.ticket(2721, "task", "done", s.on("2026-03-09T09:00"), "Money back: a look before it goes out",
             "Finance wants a day to question a scan before the money for it leaves.",
             [("Sander Kuipers", s.at(HOLD_DAY, "10:30"), "Live since this morning: a credit goes to the bank once it has been open two "
               "nights. A younger one waits for the transfer after.")])
    s.ticket(2722, "task", "done", s.at(-19, "10:00"), "The customer app is out",
             "The app goes live on Monday next week, with the account pages and the switch for stand-ins. It takes over from the "
             "website for most people.",
             [("Mirela Dobre", s.at(APP_DAY, "07:45"), "Live. A turn of the switch carries the moment the phone had, its own clock "
               "and zone and all."),
              ("Joris Feenstra", s.at(APP_DAY + 1, "09:20"), "First day looks fine on the account pages. People who only ever used "
               "the website keep doing that for now, and the website sends what it sent before.")])
    s.ticket(2723, "task", "done", s.at(-20, "11:00"), "The table of the switch keeps growing",
             "Every turn of the switch since the start is still in the store of the picking, and a customer who plays with it leaves "
             "a row each time. Only what counts is of any use to us.",
             [("Mirela Dobre", s.at(CLEAR_DAY - 1, "10:30"), "A job at 03:00 clears out what no longer counts, from tonight.")])
    s.ticket(2724, "task", "done", s.at(-18, "15:00"), "Offers on the articles that run out most",
             "Two for a price and three for two on fresh and dairy, from Friday next week. A stand-in for a line on an offer keeps "
             "the price of the offer: the promise is about what the customer paid.",
             [("Joris Feenstra", s.at(OFFER_DAY, "08:00"), "The offers are up."),
              ("Sander Kuipers", s.at(OFFER_DAY, "11:30"), "They are on the order lines at the checkout. Head office carries what "
               "an offer takes off, so for the shops a line is still worth its list price, and the same goes for what we claim "
               "from a supplier.")])
    s.ticket(2725, "task", "done", s.at(-15, "09:40"), "Drivers say why a stand-in comes back",
             "The driver app gets a choice in place of one button.",
             [("Sander Kuipers", s.at(REASON_DAY, "07:30"), "Drivers with the new version pick one: not wanted (`not_wanted`), allergy "
               "(`allergy`), damaged, or kept after all. For the first two it is as before, the money goes back. Who has the old "
               "version still sends `refused`.")])
    s.ticket(2726, "task", "done", s.at(-17, "12:00"), "Stickers come off in the cold",
             "The sticker with the number of the pick curls on anything from the cold store, and drivers key it by hand.",
             [("Mirela Dobre", s.at(-12, "07:00"), "Other paper on both printers. Tell me when one still comes off.")])
    s.ticket(2727, "task", "done", s.at(-14, "13:00"), "Fresh counter in Almere",
             "Cheese and meat by weight. When a packed article is out, the picker may take it from the counter.",
             [("Noor Haddou", s.at(COUNTER_DAY, "06:30"), "Open. Weighed ones come with their grams."),
              ("Noor Haddou", s.at(COUNTER_DAY, "08:10"), "For a weighed one the price on the message is what the counter has on its "
               "label, which is the price of a kilo. Packed ones are priced by the piece, as ever.")])
    s.ticket(2728, "task", "open", s.at(-6, "11:30"), "Stand-in figures for the quarter",
             "On %s I take the debits, the credits and the shares of the shops for the quarter out of the stores, as they stand then. "
             "What a customer or a shop still has to get back ends up in the figures that way." % s.day(5),
             [("Sander Kuipers", s.at(-5, "09:05"), "The stores are the book for this. There is no correction sheet on the side, so what "
               "is in them has to be right, row for row.")])
    s.ticket(2729, "task", "open", s.at(-7, "10:20"), "Offers for pickup orders too",
             "From %s the offers count for pickup orders as well." % s.day(4),
             [("Mirela Dobre", s.at(-2, "11:00"), "The till already sends what the offer took off. Nothing else to do on our side as "
               "far as I know.")], links=(2724,))


_REC, _CO, _SW, _LS = "../records", "../checkout-api", "../settlement-worker", "../ledger-service"


def _ask(store, sql):
    return 'sqlite3 -list %s/%s.db "%s"' % (_REC, store, sql)


def _by(repo, path, subject, name):
    """The two steps from a file to the commit that brought its fault: which commits touched it, and what the one did."""
    return [("git -C %s log --format='%%h %%s' -- %s" % (repo, path), r"^(?P<%s>\w+) %s" % (name, re.escape(subject))),
            ("git -C %s show {%s}" % (repo, name), r"^-    ")]


_PICK = "checkout-api/standin_picks"
TRAIL = [
    ("../bin/tkt show HB-2720",
     r"(?s)\A(?=.*linked: (?P<figures>HB-\d+))(?=.*Order (?P<zone>SO\d+), says she had)(?=.*Order (?P<old>SO\d+), turned stand-ins)"
     r"(?=.*of order (?P<tray>SO\d+)\. It was a small tray)(?=.*Order (?P<deal>SO\d+), bought on an offer)"
     r"(?=.*Order (?P<food>SO\d+), gave the stand-in back to the driver)"
     r"(?=.*Order (?P<late>SO\d+), gave the stand-in back on [\d-]+\. Our screen)"),
    ("../bin/tkt show {figures}", r"as they stand"),
    ("../bin/tkt search switch", r"^(?P<app>HB-\d+) +task +done .*The customer app is out"),
    ("../bin/tkt show {app}", r"its own clock"),
    ("cat %s/docs/standin_picks.md" % _CO, r"last turn of the switch"),
    (_ask(_PICK, "SELECT account, ok, at FROM picks WHERE order_no = '{zone}'"), r"^(?P<account>AC-\d+)\|1\|"),
    (_ask(_PICK, "SELECT allowed, at FROM switches WHERE account = '{account}'"), r"^0\|[\d-]+T[\d:]+\+0\d:00"),
    ("cat %s/%s" % (_CO, _PICKS), r"at <= \?")] + _by(_CO, _PICKS, TURN, "turn") + [
    (_ask(_PICK, "SELECT account, ok FROM picks WHERE order_no = '{old}'"), r"^(?P<gone>AC-\d+)\|1"),
    ("../bin/logs standin-picks --grep {gone}", r"switch cleared account=AC-\d+ allowed=0"),
    ("git -C %s log --format='%%h %%s' -- %s" % (_CO, _PICKS), r"^(?P<tidy>\w+) %s" % re.escape(TIDY)),
    ("git -C %s show {tidy}" % _CO, r"^\+.*DELETE FROM switches"),
    (_ask("ledger-service/standin_shares", "SELECT pick, grams, sub_cents FROM picks WHERE order_no = '{tray}'"),
     r"^(?P<tray_pick>SP-\d+)\|[1-9]\d*\|"),
    (_ask("ledger-service/standin_shares", "SELECT cents FROM entries WHERE pick = '{tray_pick}'"), r"^\d+"),
    ("cat %s/docs/standin_shares.md" % _LS, r"## Putting a share right"),
    (_ask("checkout-api/standin_door", "SELECT msg FROM refusals WHERE order_no = '{late}'"), r"^(?P<back>\w+-\d+)"),
    (_ask("settlement-worker/standin_credits", "SELECT day, state, sent_on FROM credits WHERE refusal = '{back}'"),
     r"^[\d-]+\|sent\|(?P<sent>[\d-]+)"),
    ("../bin/logs standin-credits --grep '{sent}.*credits sent'", r"count=(?P<took>\d+) cents="),
    (_ask("settlement-worker/standin_credits", "SELECT COUNT(*) - {took} FROM credits WHERE sent_on = '{sent}'"), r"^[1-9]\d*$"),
    ("cat %s/settlement_worker/standin_credits/send.py" % _SW, r"date\(\?")] + _by(
        _SW, "settlement_worker/standin_credits/send.py", HOLD, "hold") + [
    (_ask(_PICK, "SELECT off_cents, cents_each, sub_cents FROM picks WHERE order_no = '{deal}'"), r"^[1-9]\d*\|"),
    ("cat settlement_worker/standin_debits/run.py", r"cents_each"),
    ("../bin/deploys history standin-debits", r"1\.3\.0"),
    (_ask("checkout-api/standin_door", "SELECT msg, reason FROM refusals WHERE order_no = '{food}'"), r"^(?P<scan>\w+-\d+)\|allergy"),
    (_ask("settlement-worker/standin_credits", "SELECT COUNT(*) FROM credits WHERE refusal = '{scan}'"), r"^0$"),
    ("cat settlement_worker/standin_credits/run.py", r"r\.reason = 'refused'")] + _by(
        _SW, "settlement_worker/standin_credits/run.py", KEPT, "kept") + [
    ("../bin/deploys show standin-debits prod", r"provider += \"bankpay\""),
    ("../bin/logs standin-picks --grep 'price list taken'", r"articles=\d+"),
    ("cat %s/docs/standin_counter.md" % _CO, r"never more than"),
]


_SENT = "the day a transfer took money that was debited on an earlier day"
NOT_SINCE = {
    "zone": {-9: _SENT},
    "cleared": {-4: _SENT},
    "weight": {-4: _SENT},
    "offer": {-4: _SENT},
    "reason": {-7: "the day a stand-in was picked that came back a day later, with the first of the new reasons",
               -4: _SENT, -2: "the day support gave money from the till for one of them"},
    "marked": {-14: "the day a stand-in was picked whose money was held back later",
               -13: "the day the change went out and the credits were made: none was marked before the transfer two days later"},
}


def releases(s):
    def out(job, repo, version, subject, by, staging, prod, *tags):
        s.deploy(job, "staging", s.at(staging, "14:00"), version, repo, subject, by)
        s.deploy(job, "prod", s.at(prod, "10:15"), version, repo, subject, by, *tags)

    out("standin-picks", CO, "1.0.0", "picks: what goes in when a shelf is empty", "Mirela Dobre", -58, -57)
    out("standin-door", CO, "1.0.0", "door: the drivers scan what comes back", "Mirela Dobre", -55, -54)
    out("standin-debits", SW, "1.0.0", SWAPCOST, "Sander Kuipers", -54, -53, "offer")
    out("standin-credits", SW, "1.0.0", "credits: money back for what came back", "Sander Kuipers", -50, -49)
    out("standin-shares", LS, "1.0.0", PART, "Noor Haddou", -48, -47, "weight")
    out("standin-claims", LS, "1.0.0", "claims: suppliers pay for what they left out", "Noor Haddou", -44, -43)
    out("standin-counter", CO, "1.0.0", "counter: pickup orders pay at the shop", "Mirela Dobre", -42, -41)
    out("standin-debits", SW, "1.1.0", "debits: the transfer of a Monday and a Wednesday", "Sander Kuipers", -37, -36)
    out("standin-credits", SW, "1.1.0", KEPT, "Sander Kuipers", -35, -34, "reason")
    out("standin-picks", CO, "1.1.0", TURN, "Mirela Dobre", -28, -27, "zone")
    out("standin-picks", CO, "1.2.0", WEIGHED, "Mirela Dobre", -24, -23, "weight")
    out("standin-debits", SW, "1.2.0", "debits: a weighed one by its grams", "Sander Kuipers", -23, -22)
    out("standin-shares", LS, "1.1.0", GRAMS, "Noor Haddou", -21, -20, "weight")
    out("standin-picks", CO, "1.3.0", OFFER, "Mirela Dobre", -20, -19, "offer")
    out("standin-debits", SW, "1.3.0", OFFERCOPY, "Sander Kuipers", -19, -18, "offer")
    out("standin-credits", SW, "1.2.0", "credits: the transfer of a Monday and a Wednesday", "Sander Kuipers", -18, -17)
    out("standin-picks", CO, "1.4.0", TIDY, "Mirela Dobre", CLEAR_DAY - 3, CLEAR_DAY - 1, "cleared")
    out("standin-credits", SW, "1.3.0", HOLD, "Sander Kuipers", HOLD_DAY - 3, HOLD_DAY, "marked")
    for job, key, val, day, who, why in (
            ("standin-picks", "app_switch", True, APP_DAY, "Mirela Dobre", "HB-2722"),
            ("standin-picks", "fresh_counter", True, COUNTER_DAY, "Noor Haddou", "HB-2727"),
            ("standin-debits", "provider", "bankpay", PROVIDER_DAY, "Sander Kuipers", "new contract")):
        s.setting(job, "staging", s.at(day - 3, "07:30"), key, val, who, why)
        s.setting(job, "prod", s.at(day, "06:30") if day != PROVIDER_DAY else s.at(day, "09:00"), key, val, who, why)


def build(s):
    orders, others = world(s)
    checkout(s, orders, others)
    made = debits(s, orders)
    chosen, till = from_the_till(s, orders, made)
    credits(s, orders)
    shares(s, orders)
    claims(s, orders)
    counter(s)
    noise(s, orders)
    lines = complaints(s, orders)
    tracker(s, lines, chosen, till)
    releases(s)
    s.fault("zone", (CO, TURN, [_PICKS, _PSTORE]), (s.day(APP_DAY), s.day(APP_DAY + 1)), ("zone",))
    s.fault("cleared", (CO, TIDY, [_PICKS, _PSTORE, _PMAIN]), (s.day(CLEAR_DAY), s.day(CLEAR_DAY + 1)), ("cleared",))
    s.fault("weight", [(LS, PART, [_BOOK]), (LS, GRAMS, [_BOOK, _SSTORE]), (CO, WEIGHED, [_PICKS, _PSTORE])],
            (s.day(COUNTER_DAY), s.day(COUNTER_DAY + 1)), ("weight",))
    s.fault("offer", [(SW, SWAPCOST, [_DEB]), (CO, OFFER, [_PICKS, _PSTORE]), (SW, OFFERCOPY, [_DEB, _DSTORE])],
            (s.day(OFFER_DAY), s.day(OFFER_DAY + 1)), ("offer",))
    s.fault("reason", (SW, KEPT, [_CRED]), s.day(REASON_DAY), ("reason",))
    s.fault("marked", (SW, HOLD, [_SEND]), s.day(HOLD_DAY + 2), ("marked",))
    s.lead("prices", "the new price list of Monday", r"price ?list|prices", ["before-prices", "right-after-prices"])
    s.lead("provider", "the new payment provider", r"provider|bankpay", ["before-provider", "right-after-provider"])
    s.neighbour(CO, "counter: pickup orders pay at the shop")
    for number, (_, behind) in enumerate(lines, 1):
        s.report(number, behind)
