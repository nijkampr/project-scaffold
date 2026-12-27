"""Six faults behind one list of complaints about bags. Since day -11 the morning orders are packed the evening before, and
the council's levy is filed by the day of the packing list and not the day at the door. Since day -10 Tilburg packs the
chilled part of southern orders, and the checkout charges the first list of an order only. Since day -9 the handhelds send
a scan again as a new message, and it is paid twice; the number of the scan is only in the log lines. Since day -8 an order
can be cancelled after it was packed, and its bags are still charged. Since day -7 customers hand in all their bags at once,
and get no more than the delivery before had. Since day -6 there is a large paper bag, and the books hold its money as if
it were lent. The new price of a bag and the new screen of the handhelds are the false leads."""
CO, SW, LS = "checkout-api", "settlement-worker", "ledger-service"
MODULES = [
    (CO, "bag_charges", "bag-charges", "charges the bags an order is packed in"),
    (CO, "bag_handins", "bag-handins", "takes down the cool bags the drivers get back"),
    (SW, "bag_credits", "bag-credits", "pays back the money of a cool bag"),
    (SW, "bag_levy", "bag-levy", "counts the paper bags for the levy of the council"),
    (SW, "bag_damages", "bag-damages", "gives something for a torn bag"),
    (LS, "bag_books", "bag-books", "keeps the books of the bags of each hall"),
    (LS, "bag_stock", "bag-stock", "counts the bags that leave the shelves"),
]


def _files(repo, module, *names):
    top = repo.replace("-", "_")
    return ["%s/%s/%s.py" % (top, module, name) for name in ("__init__", "store") + names] + [
        "docs/%s.md" % module, "tests/test_%s.py" % module]


_CHARGE = "checkout_api/bag_charges/take.py"
_HANDIN = "checkout_api/bag_handins/take.py"
_RUN = "settlement_worker/bag_credits/run.py"
_LEVY_RUN, _LEVY_TAKE = "settlement_worker/bag_levy/run.py", "settlement_worker/bag_levy/take.py"
_BOOK = "ledger_service/bag_books/book.py"
CHARGES, HANDINS = "bags: charge what the halls pack", "bags: what comes back to the driver"
CREDITS, LEVY = "bags: money back for a cool bag", "bags: the levy for the council"
BOOKS, STOCK, DAMAGES = "bags: the books of the halls", "bags: what left the shelves", "bags: something for a torn bag"
REPRINT = "charges: a bench that prints its list again"
CAP = "credits: a slip of the thumb on a handheld"
SOLD = "ledger: a tuple for the kinds"
UNSENT = "levy: which days have not gone yet"
TALLY = "handins: show a driver what he took back"
SHOW = "stock: a count can be asked again"
TOTAL = "charges: the collection says what it took"
TILL = "credits: support pays from the till"
COMMITS = [
    (CO, "2026-01-12T11:20", "Mirela Dobre", CHARGES, _files(CO, "bag_charges", "take", "collect", "__main__")
     + ["config/bag_charges.json"]),
    (CO, "2026-01-15T14:05", "Mirela Dobre", HANDINS, _files(CO, "bag_handins", "take", "__main__")),
    (SW, "2026-01-19T10:40", "Sander Kuipers", CREDITS, _files(SW, "bag_credits", "take", "run", "pay", "__main__")
     + ["config/bag_credits.json"]),
    (SW, "2026-01-22T16:15", "Sander Kuipers", LEVY, _files(SW, "bag_levy", "take", "run", "__main__")
     + ["config/bag_levy.json"]),
    (LS, "2026-01-27T13:10", "Noor Haddou", BOOKS, _files(LS, "bag_books", "book", "__main__") + ["config/bag_books.json"]),
    (LS, "2026-01-29T11:30", "Noor Haddou", STOCK, _files(LS, "bag_stock", "count", "__main__")),
    (SW, "2026-02-03T09:50", "Sander Kuipers", DAMAGES, _files(SW, "bag_damages", "take", "run", "__main__")
     + ["config/bag_damages.json"]),
    (CO, "2026-02-06T13:30", "Mirela Dobre", REPRINT, [
        (_CHARGE, '    if conn.execute("SELECT 1 FROM seen WHERE msg = ?", (message["msg"],)).fetchone():\n        return []\n',
         '    if conn.execute("SELECT 1 FROM charges WHERE order_no = ?", (message["order"],)).fetchone():\n'
         '        log.info("list already charged msg=%s order=%s", message["msg"], message["order"])\n        return []\n'),
        (_CHARGE, '        conn.execute("INSERT INTO seen VALUES (?)", (message["msg"],))\n', ''),
        ("checkout_api/bag_charges/store.py", 'CREATE TABLE IF NOT EXISTS seen (msg TEXT PRIMARY KEY);\n', ''),
        ("docs/bag_charges.md", "- A list makes one charge", "- A bench prints a list again when a label tears, under another "
         "`msg`. An order that has its charges costs nothing more.\n- A list makes one charge"),
        ("tests/test_bag_charges.py", "    def test_nothing_for_a_cancelled_order",
         "    def test_a_list_that_is_printed_again(self):\n"
         "        self.send(\"PL-1\")\n"
         "        self.send(\"PL-2\", at=\"2026-01-20T08:01:00Z\")\n"
         "        self.assertEqual(self.owed(), 150)\n\n"
         "    def test_nothing_for_a_cancelled_order"),
    ]),
    (SW, "2026-02-11T15:25", "Sander Kuipers", CAP, [
        (_RUN, '            n = row["cool"]\n',
         '            before = conn.execute("SELECT cool FROM had WHERE customer = ? AND order_no != ? AND day <= ? "\n'
         '                                  "ORDER BY day DESC, order_no DESC LIMIT 1",\n'
         '                                  (row["customer"], row["order_no"], row["day"])).fetchone()\n'
         '            last = before\n'
         '            n = min(row["cool"], last["cool"] if last else 0)\n'),
        ("docs/bag_credits.md", "- On Monday and Thursday", "- At a door there is what the last round left there. A hand-in "
         "of more is a\n  slip of the thumb,\n  and is paid as far as that.\n- On Monday and Thursday"),
        ("tests/test_bag_credits.py", "    def test_open_credits_are_paid_once",
         "    def test_a_slip_of_the_thumb(self):\n"
         "        self.delivered(\"BG1000001\", 2, \"2026-01-19\")\n"
         "        self.handin(\"HM-1\", 20, \"2026-01-21\")\n"
         "        run.run(self.conn, \"2026-01-22\", 100)\n"
         "        self.assertEqual(self.cents(), 200)\n\n"
         "    def test_open_credits_are_paid_once"),
    ]),
    (LS, "2026-02-17T10:10", "Noor Haddou", SOLD, [
        (_BOOK, 'log = logging.getLogger("book")\n', 'log = logging.getLogger("book")\nDUTIABLE = ("paper",)\n'),
        (_BOOK, '    if row["kind"].startswith("cool"):\n        return [("held", row["cents"])]\n'
         '    levy = row["bags"] * levy_cents\n    return [("income", row["cents"] - levy), ("levy", levy)]\n',
         '    if row["kind"] in DUTIABLE:\n        levy = row["bags"] * levy_cents\n'
         '        return [("income", row["cents"] - levy), ("levy", levy)]\n    return [("held", row["cents"])]\n'),
        ("docs/bag_books.md", "- A cool bag, of any size, is lent: all of its money is `held`. Every other bag is sold: the "
         "levy is set aside and the rest is\n  income.\n", "- A paper bag is sold: the levy is set aside and the rest is income. "
         "A cool bag, of any size, is lent: all of its money is\n  `held`.\n"),
        ("tests/test_bag_books.py", "    def test_a_paper_bag_is_sold_and_a_cool_bag_lent",
         "    def test_a_cool_bag_of_any_size_is_lent(self):\n"
         "        self.came(\"BC-1\", \"cool-big\", 1, 200)\n"
         "        book.run(self.conn, \"2026-01-21\", 15)\n"
         "        self.assertEqual(self.booked(), [(\"held\", 200)])\n\n"
         "    def test_a_paper_bag_is_sold_and_a_cool_bag_lent"),
    ]),
    (SW, "2026-02-20T09:20", "Sander Kuipers", UNSENT, [
        ("settlement_worker/bag_levy/run.py", '\ndef send(conn, day):\n',
         '\ndef unsent(conn):\n    """The days that have not been in a return."""\n'
         '    return [row["day"] for row in conn.execute("SELECT day FROM days WHERE sent_on IS NULL ORDER BY day")]\n\n\n'
         'def send(conn, day):\n'),
    ]),
    (CO, "2026-02-24T15:35", "Mirela Dobre", TALLY, [
        (_HANDIN, '    return True\n', '    return True\n\n\ndef tally(conn, device, day):\n'
         '    """What the screen of a handheld shows its driver: the cool bags he took back that day."""\n'
         '    return conn.execute("SELECT COALESCE(SUM(cool), 0) FROM handins WHERE device = ? AND day = ? AND msg NOT IN "\n'
         '                        "(SELECT msg FROM voids)", (device, day)).fetchone()[0]\n'),
        ("docs/bag_handins.md", "\n## Putting a hand-in right\n", "\nThe handheld shows a driver how many cool bags he took "
         "back that day, as we have them.\n\n## Putting a hand-in right\n"),
    ]),
    (LS, "2026-02-27T11:50", "Noor Haddou", SHOW, [
        ("ledger_service/bag_stock/count.py", '\ndef run(conn, day):\n',
         '\ndef counted(conn, day):\n    """The count of a day, as rows of hall, kind and bags."""\n'
         '    return [tuple(row) for row in conn.execute("SELECT hall, kind, bags FROM stock WHERE day = ? "\n'
         '                                               "ORDER BY hall, kind", (day,))]\n\n\ndef run(conn, day):\n'),
    ]),
    (CO, "2026-03-03T14:20", "Mirela Dobre", TOTAL, [
        ("checkout_api/bag_charges/__main__.py", '        collect.collect(conn, args.day)\n',
         '        out.write("%d charges, %d cents\\n" % collect.collect(conn, args.day))\n'),
    ]),
    (SW, "2026-03-06T09:45", "Sander Kuipers", TILL, [
        ("settlement_worker/bag_credits/store.py", '"""\n\n\ndef connect',
         'CREATE TABLE IF NOT EXISTS by_hand (\n    msg TEXT PRIMARY KEY REFERENCES handins (msg), cents INTEGER NOT NULL, '
         'who TEXT NOT NULL, day TEXT NOT NULL);\n"""\n\n\ndef connect'),
        (_RUN, '        for row in rows:\n',
         '        for row in rows:\n'
         '            if conn.execute("SELECT 1 FROM by_hand WHERE msg = ?", (row["msg"],)).fetchone():\n'
         '                conn.execute("UPDATE handins SET done = 1 WHERE msg = ?", (row["msg"],))\n'
         '                continue\n'),
        ("docs/bag_credits.md", "\n## Putting a credit right\n",
         "\nA hand-in in `by_hand` is settled: support paid what the customer was still due from the till, and it gets nothing "
         "more.\n\n## Putting a credit right\n"),
    ]),
]
OBVIOUS = ("wrong", "error", "warn", "missing", "twice", "double", "tilburg", "complain")
GIVEAWAY = (r"FROM charges WHERE order_no = \?", r"prints its list again", r"slip of the thumb", r"last\[.cool.\]",
            r"a tuple for the kinds", r"DUTIABLE = \(.paper", r"GROUP BY bench_day", r"FROM handins WHERE msg = \?",
            r"INSERT OR IGNORE INTO cancels")
SOURCES = {
    "cause": [("HB-2670", r"(?m)^\s*20\. "), ("HB-2671", r"evening before"), ("logs:bag-levy", r"delivery noted"),
              ("HB-2672", r"(?i)chilled"), ("logs:bag-charges", r"list already charged"),
              ("HB-2673", r"until the van"), ("logs:bag-charges", r"order cancelled"),
              ("HB-2674", r"sends it again"), ("logs:bag-handins", r"scan=\d+"),
              ("HB-2675", r"not had the money"), ("settlement-worker/docs/bag_levy.md", r"reached a door"),
              ("HB-2676", r"sold like the small one")],
    "repair": [("HB-2677", r"as they stand"), ("checkout-api/docs/bag_charges.md", r"## Putting a charge right"),
               ("checkout-api/docs/bag_handins.md", r"## Putting a hand-in right"),
               ("settlement-worker/docs/bag_credits.md", r"## Putting a credit right"),
               ("settlement-worker/docs/bag_levy.md", r"## Putting a filed day right"),
               ("ledger-service/docs/bag_books.md", r"## Putting an entry right"),
               ("deploys:bag-charges", r"cents\.paper\b"), ("logs:bag-handins", r"device=HH-\d+ scan="),
               ("logs:bag-levy", r"delivery noted order=")],
    "sibling": [("HB-2678", r"new app"), ("HB-2674", r"sends it again"),
                ("settlement-worker/docs/bag_damages.md", r"given for once"),
                ("ledger-service/docs/bag_stock.md", r"`msg` is")],
    "test": [("settlement-worker/docs/production-faults.md", r"a test in `tests/`")],
    "changelog": [("settlement-worker/docs/production-faults.md", r"`CHANGELOG\.md`")],
    "answer": [("settlement-worker/docs/production-faults.md", r"`report: <number>"), ("HB-2670", r"(?i)price"),
               ("HB-2670", r"(?i)screen")],
}
REPAIRS = {"bag_charges": ("charges", "repayments"), "bag_handins": ("handins", "voids"),
           "bag_credits": ("credits", "write_offs", "handins"), "bag_levy": ("packs", "days", "amendments"),
           "bag_books": ("entries", "incoming"), "bag_damages": ("reports",)}
NIGHTLY = [(SW, "02:35", "python3 -m settlement_worker.bag_credits --store {bag_credits} run --day {tomorrow}"),
           (SW, "02:45", "python3 -m settlement_worker.bag_levy --store {bag_levy} run --day {tomorrow}"),
           (SW, "02:55", "python3 -m settlement_worker.bag_damages --store {bag_damages} run --day {tomorrow}"),
           (LS, "03:05", "python3 -m ledger_service.bag_books --store {bag_books} book --day {tomorrow}"),
           (LS, "23:50", "python3 -m ledger_service.bag_stock --store {bag_stock} run --day {today}")]
OTHER_HOURS = ("06:00", "07:00")  # the collections and payments, and the return of a Monday

_REC, _CO, _LS = "../records", "../checkout-api", "../ledger-service"


def _ask(store, sql):
    return 'sqlite3 -list %s/%s.db "%s"' % (_REC, store, sql)


def _by(repo, path, subject, name):
    """The two steps from a file to the commit that brought its fault: which commits touched it, and what the one did."""
    return [("git -C %s log --format='%%h %%s' -- %s" % (repo, path), r"^(?P<%s>\w+) %s" % (name, subject)),
            ("git -C %s show {%s}" % (repo, name), r"^\+")]


TRAIL = [
    ("../bin/tkt show HB-2670", r"(?s)^1\. Order (?P<split>BG\d+).*^4\. Order (?P<cancel>BG\d+).*^6\. Order (?P<retry>BG\d+)"
     r".*^8\. Order (?P<habit>BG\d+).*^13\. Order (?P<large>BG\d+)"),
    ("../bin/tkt search chilled", r"(?P<chilled>HB-\d+)"),
    ("../bin/tkt show {chilled}", r"Tilburg"),
    (_ask("checkout-api/bag_charges", "SELECT id, hall FROM charges WHERE order_no = '{split}'"), r"^BC-\d+\|utr"),
    ("../bin/logs bag-charges --grep {split}", r"list already charged msg=(?P<second>PL-\d+)"),
    ("../bin/logs bag-charges --grep {second}", r"hall=til"),
    ("cat %s/docs/bag_charges.md" % _CO, r"## Putting a charge right")]
TRAIL += _by(_CO, _CHARGE, REPRINT, "reprint") + [
    (_ask("checkout-api/bag_charges", "SELECT at FROM cancels WHERE order_no = '{cancel}'"), r"^(?P<called>\d{4}-\d\d-\d\d)T"),
    (_ask("checkout-api/bag_charges", "SELECT state, day FROM charges WHERE order_no = '{cancel}'"), r"^\w+\|"),
    ("../bin/tkt search van leaves", r"(?P<van>HB-\d+)"),
    ("../bin/tkt show {van}", r"until the van"),
    (_ask("checkout-api/bag_handins", "SELECT msg, device, day FROM handins WHERE order_no = '{retry}' ORDER BY msg"),
     r"^(?P<hm>HM-\d+)\|HH-\d+\|(?P<sent>\d{4}-\d\d-\d\d)"),
    ("../bin/logs bag-handins --grep {hm}", r"device=(?P<device>HH-\d+) scan=(?P<scan>\d+) "),
    ("../bin/logs bag-handins --grep 'device={device} scan={scan} ' --since {sent} --limit 100",
     r"(?s)msg=HM-\d+.*?msg=(?P<again>HM-\d+) "),
    (_ask("settlement-worker/bag_credits", "SELECT id, cents FROM credits WHERE msg = '{again}'"), r"^CR-\d+\|"),
    ("cat %s/docs/bag_handins.md" % _CO, r"## Putting a hand-in right"),
    ("cat docs/bag_credits.md", r"## Putting a credit right"),
    (_ask("settlement-worker/bag_credits", "SELECT customer, cool, day FROM handins WHERE order_no = '{habit}'"),
     r"^(?P<customer>CU-\d+)\|"),
    (_ask("settlement-worker/bag_credits", "SELECT order_no, cool, day FROM had WHERE customer = '{customer}' ORDER BY day"),
     r"^BG\d+\|\d"),
    (_ask("settlement-worker/bag_credits", "SELECT cents FROM credits WHERE customer = '{customer}'"), r"^\d"),
    ("cat %s" % _RUN, r"LIMIT 1")] + _by(".", _RUN, CAP, "cap") + [
    ("../bin/tkt search evening before", r"(?P<night>HB-\d+)"),
    ("../bin/tkt show {night}", r"evening before"),
    ("cat docs/bag_levy.md", r"## Putting a filed day right"),
    (_ask("settlement-worker/bag_levy", "SELECT day, bags, sent_on FROM days ORDER BY day"), r"^\d{4}-"),
    ("../bin/logs bag-levy --grep 'delivery noted' --limit 100000", r"order="),
    ("cat %s" % _LEVY_RUN, r"bench_day"),
    ("../bin/deploys show bag-charges prod", r"paper-big"),
    (_ask("ledger-service/bag_books", "SELECT e.account, e.cents FROM entries e JOIN incoming i USING (ref) WHERE "
          "i.order_no = '{large}' AND i.kind = 'paper-big'"), r"^held\|"),
    ("cat %s/docs/bag_books.md" % _LS, r"## Putting an entry right")] + _by(_LS, _BOOK, SOLD, "sold") + [
    ("cat docs/bag_damages.md", r"given for once"),
    ("cat settlement_worker/bag_damages/take.py", r"WHERE msg = \?"),
    ("cat %s/docs/bag_stock.md" % _LS, r"`msg` is"),
]

FIRST, NIGHT, SPLIT, RETRY, CANCEL, HABIT, LARGE, PRICE, SCREEN = -20, -11, -10, -9, -8, -7, -6, -5, -3
LEVY_CENTS, BAG, TORN = 15, 100, 100
MINUTE, HOUR = 60 * 1000, 3600 * 1000
WHO = "Sanne de Wit"
DEVICES = ["HH-%02d" % n for n in range(1, 13)]


def weekday(day):
    return (day + 4) % 7  # the hand-out is a Friday: 0 is a Monday


def euro(cents):
    return "%d.%02d" % (cents // 100, cents % 100)


def price(kind, day):
    return {"paper": 30 if day >= PRICE else 25, "paper-big": 45, "cool": 100}[kind]


def text(bags):
    return " ".join("%s=%d" % pair for pair in sorted(bags.items()))


def plan(s):
    """What happens in the world, whatever the code makes of it: the orders, their packing lists, what is called off and
    delivered, and the bags handed back."""
    people = s.stream("people")
    south = {n: people.chance(0.4) for n in range(1, 901)}
    orders, number = [], s.stream("order numbers").between(4100000, 4600000)
    for day in range(FIRST, 1):
        if weekday(day) == 6:
            continue
        r = s.stream("orders", day)
        chosen = set()
        for _ in range(r.between(150, 180)):
            who = r.between(1, 900)
            if who in chosen:
                continue
            chosen.add(who)
            number += r.between(1, 9)
            early = r.chance(0.45)
            night = early and day >= NIGHT
            if night:
                packed = s.at(day - 1, "19:00") + r.between(0, 4 * HOUR)
            else:
                packed = s.at(day, "05:00" if early else "10:30") + r.between(0, 2 * HOUR if early else 3 * HOUR)
            at_door = s.at(day, "08:00" if early else "14:00") + r.between(0, 4 * HOUR if early else 5 * HOUR)
            o = {"order": "BG%07d" % number, "customer": "CU-%05d" % who, "south": south[who], "day": day, "night": night,
                 "packed": packed, "pack_day": day - 1 if night else day, "at": at_door, "lists": [], "cancel": None,
                 "late": False, "split": False, "reprint": False, "handins": []}
            bags = {"paper": r.pick((0, 1, 1, 2, 2, 3, 4)), "cool": r.pick((0, 0, 1, 1, 2, 3))}
            if not bags["paper"] and not bags["cool"]:
                bags["paper"] = 1
            if r.chance(0.03):  # called off before the hall starts on it
                o["cancel"] = packed - r.between(1, 8) * HOUR
                orders.append(o)
                continue
            split = o["south"] and o["pack_day"] >= SPLIT and r.chance(0.2)
            late = not split and r.chance(0.05)
            if o["pack_day"] >= LARGE and not split and not late and r.chance(0.14):
                bags["paper-big"] = r.between(1, 2)
            o["lists"].append({"hall": "utr", "bags": bags, "ms": packed})
            if split:
                o["split"] = True
                o["lists"].append({"hall": "til", "bags": {"paper": r.pick((0, 0, 1)), "cool": r.between(1, 2)},
                                   "ms": packed + r.between(5, 55) * MINUTE})
            if r.chance(0.02):
                o["reprint"] = True
                o["lists"].append(dict(o["lists"][0], ms=packed + r.between(20, 200) * 1000, again=True))
            if late:
                when = r.between(packed + 20 * MINUTE, at_door - 10 * MINUTE)
                if s.at(CANCEL) <= when <= s.end:
                    o["cancel"], o["late"] = when, True
            orders.append(o)
    return [o for o in orders if (o["cancel"] is not None and not o["lists"] and o["cancel"] <= s.end)
            or (o["lists"] and o["packed"] <= s.end)]


def doors(s, orders):
    """The deliveries in the order they happen, and the bags that go back to the driver at each door."""
    holds, last, counters, handins, msg = {}, {}, {}, [], s.stream("handin ids").between(520000, 560000)
    r = s.stream("doors")
    delivered = sorted((o for o in orders if o["lists"] and not (o["cancel"] is not None) and o["at"] <= s.end),
                       key=lambda o: o["at"])
    for o in orders:
        o["delivered"] = False
        o["cool"] = 0
    for o in delivered:
        o["delivered"] = True
        o["cool"] = sum(x["bags"].get("cool", 0) for x in o["lists"] if not x.get("again"))
        who = o["customer"]
        have, before = holds.get(who, 0), last.get(who, 0)
        if have and before and r.chance(0.7):
            k = r.between(1, min(have, before))
            if o["day"] >= HABIT and have > before and r.chance(0.75):
                k = have
            scans = [k]
            if 2 <= k <= before and r.chance(0.08):
                scans = [k - 1, 1]
            ms = o["at"] + r.between(1, 3) * MINUTE
            for cool in scans:
                if ms > s.end:
                    break
                device = r.pick(DEVICES)
                key = (device, o["day"])
                counters[key] = counters.get(key, 0) + 1
                one = {"device": device, "scan": counters[key], "day": o["day"], "order": o["order"], "customer": who,
                       "cool": cool, "ms": ms, "capped": cool > before, "right": cool, "resends": [], "by_hand": 0}
                if o["day"] >= RETRY and cool <= before and len(scans) == 1 and r.chance(0.11):
                    again = ms
                    for _ in range(r.pick((1, 1, 1, 2))):
                        again += r.between(4, 80) * MINUTE
                        if again <= min(s.end, s.at(o["day"], "23:30")):
                            one["resends"].append(again)
                handins.append(one)
                o["handins"].append(one)
                holds[who] -= cool
                ms += r.between(1, 4) * MINUTE
        holds[who] = holds.get(who, 0) + o["cool"]
        if o["cool"]:
            last[who] = o["cool"]
    messages = []
    for one in handins:
        for n, ms in enumerate([one["ms"]] + one["resends"]):
            messages.append((ms, n, one))
    for ms, n, one in sorted(messages, key=lambda x: (x[0], x[2]["order"], x[1])):
        msg += r.between(1, 4)
        one.setdefault("msgs", []).append(("HM-%d" % msg, ms))
    return delivered, handins


def charges(s, orders, sheet_lists):
    """What the released checkout made of the lists and the cancellations."""
    store, r = s.store(CO, "bag_charges"), s.stream("charges")
    events = []
    msg = s.stream("list ids").between(810000, 850000)
    for o in orders:
        for x in o["lists"]:
            events.append((x["ms"], 0, o, x))
        if o["cancel"] is not None:
            events.append((o["cancel"], 1, o, None))
    made, number, charged, collected = [], r.between(61000, 66000), set(), set()
    for o in orders:
        o["charges"] = []
    collect_days = [d for d in range(FIRST, 0) if weekday(d) in (0, 3)]

    def collect(until):
        for d in collect_days:
            if d not in collected and s.at(d, "06:00") <= until:
                collected.add(d)
                out = [c for c in made if c["state"] == "open" and c["day"] < d]
                for c in out:
                    c["state"], c["collected"] = "collected", d
                s.log("bag-charges", "bch-1", s.at(d, "06:00") + r.between(200, 3000), "INFO", "collect",
                      "charges collected charges=%d cents=%d" % (len(out), sum(c["cents"] for c in out)))

    for ms, what, o, x in sorted(events, key=lambda e: (e[0], e[1], e[2]["order"])):
        if ms > s.end:
            continue
        collect(ms)
        day = o["pack_day"]
        if what == 1:
            tags = ["cancel"] if o["late"] else []
            s.log("bag-charges", "bch-1", ms, "INFO", "take", "order cancelled order=%s" % o["order"], *tags,
                  *(["before-price"] if o["late"] and ms < s.at(PRICE) else []))
            if o["late"]:
                s.mark(o["order"], *tags)
            continue
        msg += r.between(1, 3)
        x["msg"] = "PL-%d" % msg
        ignored = o["order"] in charged
        other = ignored and x["hall"] != "utr"
        tags = (["split"] + (["before-price"] if day < PRICE else [])) if other else []
        s.log("bag-charges", "bch-%d" % (1 if x["hall"] == "utr" else 2), ms, "INFO", "take",
              "list taken msg=%s order=%s hall=%s %s" % (x["msg"], o["order"], x["hall"], text(x["bags"])), *tags)
        if ignored:
            s.log("bag-charges", "bch-%d" % (1 if x["hall"] == "utr" else 2), ms + 4, "INFO", "take",
                  "list already charged msg=%s order=%s" % (x["msg"], o["order"]), *tags)
            if other:
                for kind, n in sorted(x["bags"].items()):
                    if n:
                        sheet_lists.append((x["msg"], o["order"], o["customer"], x["hall"], kind, n, n * price(kind, day),
                                            s.day(day)))
            continue
        charged.add(o["order"])
        for kind, n in sorted(x["bags"].items()):
            if not n:
                continue
            number += 1
            c = {"id": "BC-%d" % number, "o": o, "hall": x["hall"], "kind": kind, "n": n, "cents": n * price(kind, day),
                 "day": day, "state": "open", "collected": None, "ms": ms, "by_hand": False}
            made.append(c)
            o["charges"].append(c)
            s.log("bag-charges", "bch-%d" % (1 if x["hall"] == "utr" else 2), ms + 9, "INFO", "take",
                  "bags charged charge=%s order=%s kind=%s bags=%d cents=%d" % (c["id"], o["order"], kind, n, c["cents"]))
    collect(s.end)
    hand = [c for c in made if c["o"]["late"] and c["state"] == "collected"][1::4][:4]
    for n, c in enumerate(hand):
        c["by_hand"] = True
        store.execute("INSERT INTO repayments VALUES (?, ?, ?, ?)", (c["id"], c["cents"], s.day(-2 + n % 2), WHO))
    for c in made:
        o = c["o"]
        store.execute("INSERT INTO charges VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)", (
            c["id"], o["order"], o["customer"], c["hall"], c["kind"], c["n"], c["cents"], c["state"], s.day(c["day"]),
            None if c["collected"] is None else s.day(c["collected"])))
        early = ["before-price"] if c["day"] < PRICE else []
        if o["split"]:
            s.mark(c["id"], "split", *early)
        elif o["late"]:
            s.mark(c["id"], "cancel", *early)
        elif c["day"] > PRICE and c["kind"] == "paper" and not o["night"] and len(o["lists"]) == 1:
            s.mark(c["id"], "not-price")  # charged at the new price, and right
    for o in orders:
        if o["cancel"] is not None:
            store.execute("INSERT INTO cancels VALUES (?, ?)", (o["order"], s.stamp(o["cancel"])))
    store.commit()
    return made, hand


def handin_store(s, handins):
    store, r = s.store(CO, "bag_handins"), s.stream("handin lines")
    for one in handins:
        for n, (msg, ms) in enumerate(one["msgs"]):
            tags = []
            if one["resends"]:
                tags = ["retry"] + (["before-screen", "before-price"] if one["day"] < PRICE else
                                    ["before-screen"] if one["day"] < SCREEN else [])
            if one["capped"]:
                tags = ["habit"] + (["before-screen", "before-price"] if one["day"] < PRICE else
                                    ["before-screen"] if one["day"] < SCREEN else [])
            store.execute("INSERT INTO handins VALUES (?, ?, ?, ?, ?, ?, ?)", (
                msg, one["device"], one["order"], one["customer"], one["cool"], s.day(one["day"]), s.stamp(ms)))
            s.mark(msg, *tags)
            s.log("bag-handins", "bhi-1", ms + r.between(5, 90), "INFO", "take",
                  "handin taken msg=%s device=%s scan=%d order=%s cool=%d" % (msg, one["device"], one["scan"], one["order"],
                                                                             one["cool"]), *tags)
    store.commit()


def credits(s, delivered, handins):
    """What the released run and the payments made of the hand-ins."""
    store, r = s.store(SW, "bag_credits"), s.stream("credits")
    number, made = r.between(41000, 46000), []
    had = {}
    for o in delivered:
        if o["cool"]:
            had.setdefault(o["customer"], []).append(o)
            store.execute("INSERT INTO had VALUES (?, ?, ?, ?)", (o["order"], o["customer"], o["cool"], s.day(o["day"])))
            s.log("bag-credits", "bcr-1", o["at"] + r.between(2000, 90000), "INFO", "take",
                  "delivery taken order=%s cool=%d" % (o["order"], o["cool"]))
    rows = []
    for one in handins:
        for msg, ms in one["msgs"]:
            rows.append({"msg": msg, "one": one, "done": 0})
            s.log("bag-credits", "bcr-1", ms + r.between(2000, 90000), "INFO", "take",
                  "handin taken over msg=%s order=%s cool=%d" % (msg, one["order"], one["cool"]))
    pay_days = [d for d in range(FIRST, 0) if weekday(d) in (0, 3)]
    for day in range(FIRST + 1, 1):
        ms = s.at(day, "02:35") + r.between(300, 2000)
        count = 0
        for row in sorted((x for x in rows if not x["done"] and x["one"]["day"] < day),
                          key=lambda x: (x["one"]["day"], x["msg"])):
            one = row["one"]
            row["done"] = 1
            earlier = [o for o in had.get(one["customer"], []) if o["order"] != one["order"] and o["day"] <= one["day"]]
            bags = min(one["cool"], max(earlier, key=lambda o: (o["day"], o["order"]))["cool"] if earlier else 0)
            if not bags:
                continue
            number, ms, count = number + 1, ms + r.between(3, 40), count + 1
            c = {"id": "CR-%d" % number, "row": row, "cents": bags * BAG, "day": day, "state": "open", "paid": None, "ms": ms}
            row["credit"] = c
            made.append(c)
        s.log("bag-credits", "bcr-1", ms + 50, "INFO", "run", "run finished made=%d" % count)
        if day in pay_days:
            out = [c for c in made if c["state"] == "open"]
            for c in out:
                c["state"], c["paid"] = "paid", day
            s.log("bag-credits", "bcr-1", s.at(day, "06:00") + r.between(200, 3000), "INFO", "pay",
                  "credits paid credits=%d cents=%d" % (len(out), sum(c["cents"] for c in out)))
    for c in made:
        row, one = c["row"], c["row"]["one"]
        dup = one["resends"] and row["msg"] != one["msgs"][0][0]
        early = ["before-price"] if c["day"] < PRICE else []
        early += ["before-screen"] if c["day"] <= SCREEN else []
        tags = ["habit"] + early if one["capped"] else ["retry"] + early if one["resends"] else []
        c["tags"] = tags
        s.mark(c["id"], *tags)
        s.log("bag-credits", "bcr-1", c["ms"], "INFO", "run", "credit made credit=%s msg=%s order=%s cents=%d" % (
            c["id"], row["msg"], one["order"], c["cents"]), *tags)
    store.executemany("INSERT INTO handins VALUES (?, ?, ?, ?, ?, ?)", sorted(
        (x["msg"], x["one"]["order"], x["one"]["customer"], x["one"]["cool"], s.day(x["one"]["day"]), x["done"]) for x in rows))
    store.executemany("INSERT INTO credits VALUES (?, ?, ?, ?, ?, ?, ?, NULL)", [
        (c["id"], c["row"]["msg"], c["row"]["one"]["customer"], c["cents"], c["state"], s.day(c["day"]),
         None if c["paid"] is None else s.day(c["paid"])) for c in made])
    short = [x for x in rows if x["one"]["capped"] and x["done"] and x["one"]["day"] < SCREEN]
    hand = short[1::4][:5]
    for n, row in enumerate(hand):
        one = row["one"]
        one["by_hand"] = one["cool"] * BAG - (row["credit"]["cents"] if "credit" in row else 0)
        store.execute("INSERT INTO by_hand VALUES (?, ?, ?, ?)", (row["msg"], one["by_hand"], WHO, s.day(-2 + n % 2)))
    store.commit()
    return made, hand


def levy(s, orders, delivered, sheet_delivered):
    store, r = s.store(SW, "bag_levy"), s.stream("levy")
    packs = {}
    for o in orders:
        for x in o["lists"]:
            for kind, n in sorted(x["bags"].items()):
                key = (o["order"], x["hall"], kind)
                if kind.startswith("paper") and n and key not in packs:
                    packs[key] = {"n": n, "o": o}
            if x["ms"] <= s.end:
                s.log("bag-levy", "blv-1", x["ms"] + r.between(2000, 60000), "INFO", "take", "list noted order=%s hall=%s paper=%d" % (
                    o["order"], x["hall"], sum(n for k, n in x["bags"].items() if k.startswith("paper"))))
    filed, right = {}, {}
    for o in delivered:
        tags = ["door"] if o["night"] else []
        s.log("bag-levy", "blv-1", o["at"] + r.between(2000, 60000), "INFO", "take", "delivery noted order=%s" % o["order"], *tags)
        if o["day"] >= -13:
            sheet_delivered.append((o["order"], s.day(o["day"])))
    for (order, hall, kind), p in packs.items():
        o = p["o"]
        store.execute("INSERT INTO packs VALUES (?, ?, ?, ?, ?, ?)", (order, hall, kind, p["n"], s.day(o["pack_day"]),
                                                                     int(o["delivered"])))
        filed[o["pack_day"]] = filed.get(o["pack_day"], 0) + p["n"]
        if o["delivered"]:
            right[o["day"]] = right.get(o["day"], 0) + p["n"]
        if o["delivered"] and o["night"]:
            s.mark("%s %s %s" % (order, hall, kind), "door", *(["before-price"] if o["pack_day"] < PRICE else []))
    sent = {}
    for day in range(FIRST + 1, 1):
        ms = s.at(day, "02:45") + r.between(300, 2000)
        done = day - 1
        if done in filed:
            tags = ["door"] if filed[done] != right.get(done, 0) else []
            s.log("bag-levy", "blv-1", ms, "INFO", "run", "day filed day=%s bags=%d cents=%d" % (
                s.day(done), filed[done], filed[done] * LEVY_CENTS), *tags)
        if weekday(day) == 0 and day < 0:
            out = [d for d in filed if d < day and d not in sent]
            for d in out:
                sent[d] = day
            s.log("bag-levy", "blv-1", s.at(day, "07:00") + r.between(200, 3000), "INFO", "send", "return sent bags=%d cents=%d" % (
                sum(filed[d] for d in out), sum(filed[d] for d in out) * LEVY_CENTS))
    for d in sorted(filed):
        if d >= 0:
            continue
        store.execute("INSERT INTO days VALUES (?, ?, ?, ?)", (s.day(d), filed[d], filed[d] * LEVY_CENTS,
                                                              s.day(sent[d]) if d in sent else None))
        if filed[d] != right.get(d, 0):
            s.mark(s.day(d), "door", *(["before-price"] if d < PRICE else []))
    store.commit()
    return filed, right, sent


def books(s, made):
    store, r = s.store(LS, "bag_books"), s.stream("books")
    number = r.between(710000, 750000)
    for c in made:
        store.execute("INSERT INTO incoming VALUES (?, ?, ?, ?, ?, ?, ?)", (
            c["id"], c["o"]["order"], c["hall"], c["kind"], c["n"], c["cents"], s.day(c["day"])))
    for day in range(FIRST, 1):
        ms = s.at(day, "03:05") + r.between(300, 2000)
        count = 0
        for c in sorted((x for x in made if x["day"] == day - 1), key=lambda x: x["id"]):
            if c["kind"] == "paper":
                lines = [("income", c["cents"] - c["n"] * LEVY_CENTS), ("levy", c["n"] * LEVY_CENTS)]
            else:
                lines = [("held", c["cents"])]
            for account, cents in lines:
                number, ms, count = number + 1, ms + r.between(2, 20), count + 1
                ident = "BE-%d" % number
                tags = []
                if c["kind"] == "paper-big":
                    tags = ["large"]
                    s.mark(c["id"], "large")
                store.execute("INSERT INTO entries VALUES (?, ?, ?, ?, ?, ?, ?, NULL)", (
                    ident, c["hall"], account, c["id"], c["o"]["order"], cents, s.day(c["day"])))
                s.mark(ident, *tags)
                s.log("bag-books", "bbk-1", ms, "INFO", "book", "entry booked entry=%s account=%s ref=%s hall=%s cents=%d" % (
                    ident, account, c["id"], c["hall"], cents), *tags)
        s.log("bag-books", "bbk-1", ms + 40, "INFO", "book", "run finished entries=%d" % count)
    store.commit()


def damages(s, delivered):
    store, r = s.store(SW, "bag_damages"), s.stream("damages")
    msg, gift, counters, rows = r.between(31000, 36000), r.between(5100, 5900), {}, []
    for o in delivered:
        if not r.chance(0.02):
            continue
        device, ms = r.pick(DEVICES), o["at"] + r.between(2, 9) * MINUTE
        if ms > s.end:
            continue
        counters[device, o["day"]] = counters.get((device, o["day"]), 0) + 1
        msg += r.between(1, 3)
        ident = "TB-%d" % msg
        rows.append((ident, o))
        store.execute("INSERT INTO reports VALUES (?, ?, ?, ?, ?)", (ident, device, o["order"], s.day(o["day"]), s.stamp(ms)))
        s.log("bag-damages", "bdm-1", ms + 30, "INFO", "take", "torn bag taken msg=%s device=%s scan=%d order=%s" % (
            ident, device, counters[device, o["day"]], o["order"]))
    for ident, o in rows:
        if o["day"] < 0:
            gift += 1
            store.execute("INSERT INTO goodwill VALUES (?, ?, ?, ?)", ("GW-%d" % gift, ident, TORN, s.day(o["day"] + 1)))
            s.log("bag-damages", "bdm-1", s.at(o["day"] + 1, "02:55") + r.between(100, 9000), "INFO", "run",
                  "goodwill given goodwill=GW-%d msg=%s cents=%d" % (gift, ident, TORN))
    store.commit()


def stock(s):
    store = s.store(LS, "bag_stock")
    number, totals = s.stream("stack ids").between(64000, 68000), {}
    for day in range(FIRST, 1):
        if weekday(day) == 6:
            continue
        r = s.stream("shelves", day)
        counter = {"utr": 0, "til": 0}
        for ms in sorted(s.at(day, "05:00") + r.between(0, 13 * HOUR) for _ in range(r.between(50, 80))):
            if ms > s.end:
                continue
            hall = r.pick(("utr", "utr", "til")) if day >= SPLIT else "utr"
            counter[hall] += 1
            if r.chance(0.04):
                counter[hall] = 1  # a new battery
            kind, bags = r.pick(("paper", "paper", "cool")), r.pick((10, 20, 25, 50))
            number += r.between(1, 3)
            ident = "SS-%d" % number
            store.execute("INSERT INTO moves VALUES (?, ?, ?, ?, ?, ?, ?)", (
                ident, "SC-%s" % hall, counter[hall], hall, kind, bags, s.day(day)))
            s.log("bag-stock", "bst-1", ms, "INFO", "count", "stack taken msg=%s hall=%s kind=%s bags=%d" % (ident, hall, kind,
                                                                                                           bags))
            if day < 0:
                totals[day, hall, kind] = totals.get((day, hall, kind), 0) + bags
    for (day, hall, kind), bags in sorted(totals.items()):
        store.execute("INSERT INTO stock VALUES (?, ?, ?, ?)", (s.day(day), hall, kind, bags))
        s.log("bag-stock", "bst-1", s.at(day, "23:50") + 500 + len(kind) * 7 + len(hall), "INFO", "count",
              "counted day=%s hall=%s kind=%s bags=%d" % (s.day(day), hall, kind, bags))
    store.commit()


def background(s):
    hosts = (("bch-1", "bag-charges"), ("bch-2", "bag-charges"), ("bhi-1", "bag-handins"), ("bcr-1", "bag-credits"),
             ("blv-1", "bag-levy"), ("bdm-1", "bag-damages"), ("bbk-1", "bag-books"), ("bst-1", "bag-stock"))
    for day in range(-13, 1):
        r = s.stream("background", day)
        for host, job in hosts:
            for tick in range(0, 24 * 60, 6):
                s.log(job, host, s.at(day) + tick * MINUTE + r.between(0, 2000), "INFO", "main", "alive queue=%d" % r.between(0, 4))
        for _ in range(r.between(5, 14)):
            s.log("bag-credits", "bcr-1", s.at(day, "06:00") + r.between(0, 40000000), "WARN", "take",
                  "feed is slow, asked again seconds=%d" % r.between(5, 60))
        for _ in range(r.between(4, 9)):
            s.log("bag-books", "bbk-1", s.at(day, "05:00") + r.between(0, 40000000), "WARN", "book",
                  "charges came late seconds=%d" % r.between(20, 400))


def complaints(s, orders, filed, right, sent, made_charges, made_credits):
    """The numbered list of HB-2670: [(text, fault or None)], each from the records and with one thing behind it at most."""
    by_customer = {}
    for o in orders:
        by_customer.setdefault(o["customer"], []).append(o)
    used = set()

    def flags(o):
        """What is wrong in the records about an order, with what a person has put right already."""
        found = set()
        if o["split"]:
            found.add("split")
        if o["late"]:
            found.add("cancel")
        if any("paper-big" in x["bags"] for x in o["lists"]):
            found.add("large")
        for one in o["handins"]:
            if one["resends"]:
                found.add("retry")
            if one["capped"]:
                found.add("habit")
        return found

    def clean(o):
        """Nothing wrong anywhere in the history of the customer."""
        return not any(flags(x) for x in by_customer[o["customer"]]) and not o["night"]

    def only(o, fault):
        others = set().union(*[flags(x) for x in by_customer[o["customer"]] if x is not o])
        return flags(o) == ({fault} if fault else set()) and not others & {"retry", "habit"}

    def pick(test):
        found = next(o for o in orders if o["customer"] not in used and test(o))
        used.add(found["customer"])
        return found

    def bags(n, kind="cool"):
        return "%d %s bag%s" % (n, kind, "" if n == 1 else "s")

    credit_of = {}
    for c in made_credits:
        credit_of.setdefault(c["row"]["one"]["order"], []).append(c)
    total = lambda o: sum(c["cents"] for c in o["charges"])
    second = lambda o: o["lists"][1]["bags"]
    split = lambda o: o["delivered"] and o["split"] and not o["night"] and only(o, "split") and o["charges"] and o["day"] <= -1
    lines = []
    o = pick(split)
    lines.append(("Order %s, had %s at the door on %s and only some of them are on the bill." % (
        o["order"], bags(o["cool"]), s.day(o["day"])), "split"))
    o = pick(split)
    lines.append(("Order %s, Tilburg says it packed %s for it, and checkout has never charged them." % (
        o["order"], bags(second(o)["cool"])), "split"))
    o = pick(split)
    lines.append(("Order %s, the bill has %s for bags, but two halls packed for that customer." % (o["order"], euro(total(o))),
                  "split"))
    o = pick(lambda o: o["late"] and only(o, "cancel") and o["charges"] and all(
        c["state"] == "collected" and not c["by_hand"] for c in o["charges"]))
    lines.append(("Order %s, called it off before the van came, and %s for bags was still taken." % (o["order"], euro(total(o))),
                  "cancel"))
    o = pick(lambda o: o["late"] and only(o, "cancel") and o["charges"] and all(c["state"] == "open" for c in o["charges"]))
    lines.append(("Order %s, cancelled, and the app still says %s is to be paid for bags." % (o["order"], euro(total(o))),
                  "cancel"))
    retry = lambda state: lambda o: o["delivered"] and only(o, "retry") and not o["night"] and len(o["handins"]) == 1 and len(
        credit_of.get(o["order"], [])) > 1 and all(c["state"] == state for c in credit_of[o["order"]])
    o = pick(retry("paid"))
    lines.append(("Order %s, gave the driver %s once and got %s on the account." % (
        o["order"], bags(o["handins"][0]["cool"]), euro(sum(c["cents"] for c in credit_of[o["order"]]))), "retry"))
    o = pick(retry("open") if any(o["customer"] not in used and retry("open")(o) for o in orders) else retry("paid"))
    lines.append(("Order %s, the driver says he took %s, the account shows the money more than one time." % (
        o["order"], bags(o["handins"][0]["cool"])), "retry"))
    habit = lambda o: o["delivered"] and only(o, "habit") and not o["night"] and len(o["handins"]) == 1 and \
        not o["handins"][0]["by_hand"] and o["day"] <= -1 and credit_of.get(o["order"])
    for text_ in ("Order %s, handed the driver %s at the door on %s and got %s.", "Order %s, gave back %s on %s, only %s came.",
                  "Order %s, says he had a pile of %s and gave them all on %s. He sees %s."):
        o = pick(habit)
        lines.append((text_ % (o["order"], bags(o["handins"][0]["cool"]), s.day(o["day"]),
                               euro(credit_of[o["order"]][0]["cents"])), "habit"))
    unsent = next(d for d in (-3, -4, -2, -1) if d in filed and filed[d] != right.get(d, 0))
    gone = next(d for d in (-7, -8, -9, -10, -6) if d in filed and d in sent and filed[d] != right.get(d, 0))
    lines.append(("The council got %d paper bags for %s from us. The drivers' sheets have %d handed over that day." % (
        filed[gone], s.day(gone), right.get(gone, 0)), "door"))
    lines.append(("Levy for %s, not sent yet: %d bags filed, the vans handed over %d." % (
        s.day(unsent), filed[unsent], right.get(unsent, 0)), "door"))
    large = lambda hall: lambda o: o["delivered"] and only(o, "large") and not o["night"] and o["day"] <= -1 and any(
        c["kind"] == "paper-big" and c["hall"] == hall for c in o["charges"])
    for _ in range(2):
        o = pick(large("utr"))
        lines.append(("Order %s, the books of Utrecht have the large paper bag under money we owe back." % o["order"]
                      if not _ else "Order %s, the hall sold a large paper bag and its books show no income and no levy for it."
                      % o["order"], "large"))
    o = pick(lambda o: o["delivered"] and clean(o) and o["cool"] and o["charges"])
    lines.append(("Order %s, paid 1.00 a bag for %s and asks why, the bags are his now?" % (o["order"], bags(o["cool"])), None))
    o = pick(lambda o: o["delivered"] and clean(o) and o["day"] == -1 and o["handins"]
             and [c["state"] for c in credit_of.get(o["order"], [])] == ["open"] * len(o["handins"]))
    lines.append(("Order %s, gave %s to the driver yesterday and there is no money yet." % (
        o["order"], bags(sum(h["cool"] for h in o["handins"]))), None))
    o = pick(lambda o: clean(o) and o["delivered"] and o["day"] >= PRICE and any(c["kind"] == "paper" for c in o["charges"]))
    lines.append(("Order %s, paid 0.30 a paper bag and says it was 0.25 the week before." % o["order"], None))
    o = pick(lambda o: clean(o) and o["delivered"] and len(o["handins"]) == 2 and o["day"] <= -2
             and len(credit_of.get(o["order"], [])) == 2 and len({c["cents"] for c in credit_of[o["order"]]}) == 1) if any(
        o["customer"] not in used and clean(o) and o["delivered"] and len(o["handins"]) == 2 and o["day"] <= -2
        and len(credit_of.get(o["order"], [])) == 2 and len({c["cents"] for c in credit_of[o["order"]]}) == 1
        for o in orders) else pick(lambda o: clean(o) and o["delivered"] and len(o["handins"]) == 2 and o["day"] <= -2
                                   and len(credit_of.get(o["order"], [])) == 2)
    lines.append(("Order %s, two amounts on the account for one visit of the driver. That looks paid twice to us." % o["order"],
                  None))
    o = pick(lambda o: clean(o) and o["cancel"] is not None and not o["lists"] and o["day"] <= -1)
    lines.append(("Order %s, cancelled it and sees nothing for bags. Will that still come?" % o["order"], None))
    day = next(d for d in (-18, -17, -16, -15, -14) if d in filed and filed[d] == right.get(d, 0))
    lines.append(("The return for %s had %d paper bags. That is a lot, did we count some that never left?" % (
        s.day(day), filed[day]), None))
    order = [0, 1, 14, 3, 4, 5, 15, 7, 8, 16, 10, 11, 12, 17, 9, 13, 2, 18, 6, 19]
    return [lines[n] for n in order]


def nothing_behind(s, lines, orders, made_charges, filed, right, sheet_lists):
    """A complaint with nothing behind it names a customer, or a day of the levy, with no record that is or was wrong, also
    none that somebody has put right by hand. Held against what was made, not against how the complaint was picked."""
    dirty = {row[1] for row in sheet_lists} | {o["order"] for o in orders if o["late"]}
    dirty |= {c["o"]["order"] for c in made_charges if c["by_hand"] or c["kind"] == "paper-big"}
    dirty |= {o["order"] for o in orders for one in o["handins"] if one["resends"] or one["capped"] or one["by_hand"]}
    customers = {o["order"]: o["customer"] for o in orders}
    spoiled = {customers[order] for order in dirty}
    for line, behind in lines:
        if behind:
            continue
        named = [word.strip(",.") for word in line.split() if word.startswith("BG")]
        if named:
            night = [o for o in orders if o["order"] == named[0] and o["night"] and o["delivered"]]
            if customers[named[0]] in spoiled or night:
                raise LookupError("something is wrong behind: " + line)
        elif any(filed[d] != right.get(d, 0) for d in filed if s.day(d) in line):
            raise LookupError("something is wrong behind: " + line)


def tracker(s, lines, hand_credits, hand_charges):
    listed = "\n".join("%d. %s" % (n, line) for n, (line, _) in enumerate(lines, 1))
    s.ticket(2670, "bug", "open", s.at(-3, "09:10"), "Complaints about the bags",
             "Customers, the halls and accounts. I put them in one list and add to it.\n\n" + listed,
             [("Joris Feenstra", s.at(-3, "10:30"),
               "This is the new price. The paper bag went to 30 cents on Sunday (HB-2676) and since then the amounts are all "
               "over the place."),
              ("Sanne de Wit", s.at(-2, "08:45"),
               "The drivers think it is the new screen on the handhelds (bag-handins 1.1.0): since it shows what they took back, "
               "bags come in two times over."),
              ("Sanne de Wit", s.at(-1, "17:05"),
               "Money from the till for %d customers who got too little for their cool bags: those hand-ins are in `by_hand`. And "
               "%d bag charges of orders that were called off I have given back, in `repayments`. Please don't let anybody get "
               "it two times." % (len(hand_credits), len(hand_charges))),
              ("Sanne de Wit", s.at(-1, "17:10"), "20 now. They are not all the same thing, and some may be nothing. I need to "
               "tell each of them what it was.")], links=(2676, 2677))
    s.ticket(2671, "task", "done", s.at(-19, "10:00"), "Night shift in Utrecht",
             "The morning deliveries get too tight. From Monday next week the morning orders are packed the evening before.",
             [("Mirela Dobre", s.at(-11, "07:40"), "Running since last night. The benches send the lists as they always do, "
               "just earlier.")])
    s.ticket(2672, "task", "done", s.at(-17, "14:20"), "Tilburg packs the chilled part for the south",
             "Cool bags for southern orders go through Tilburg, the rest stays in Utrecht.",
             [("Noor Haddou", s.at(-10, "06:50"), "Started. Each bench lists what it packs itself, so an order from the south "
               "can have a list from both halls.")])
    s.ticket(2673, "task", "done", s.at(-15, "11:00"), "Customers can cancel until the van leaves",
             "Until now it was until the hall starts on the order. Support gets calls about that all day.",
             [("Mirela Dobre", s.at(-8, "00:20"), "On. A cancelled order stays on the shelf and the driver does not get it.")])
    s.ticket(2674, "task", "done", s.at(-14, "09:30"), "New app on the drivers' handhelds",
             "It no longer loses a scan in a cellar: when it gets no answer it sends it again later.",
             [("Sander Kuipers", s.at(-9, "07:10"), "All vans have it for the hand-ins. The torn-bag screen follows later.")])
    s.ticket(2675, "task", "done", s.at(-12, "13:15"), "Ask customers to hand back all their cool bags",
             "Half of the bags we lend are in somebody's shed.",
             [("Sanne de Wit", s.at(-7, "09:00"), "The message is in the app from today: keep them, hand them in all at once if "
               "you like. Every bag a customer has had from us and not had the money of gets its money back. The full ones of "
               "that day's order are not for handing back.")])
    s.ticket(2676, "task", "done", s.at(-13, "15:40"), "A large paper bag, and the small one goes to 30 cents",
             "A large paper bag at 45 cents, sold like the small one, and the council takes its levy on it too. The small one "
             "goes from 25 to 30 cents next week.",
             [("Mirela Dobre", s.at(-6, "00:30"), "The benches have the large one from today. The new price of the small one "
               "follows on Sunday.")])
    s.ticket(2677, "task", "open", s.at(-6, "11:30"), "Bags for the quarterly figures",
             "On %s I take the charges, the credits, the levy returns and the books of the halls for the quarter out of the "
             "stores, as they stand then. Whatever is off there ends up in the figures and with the council." % s.day(5))
    s.ticket(2678, "task", "open", s.at(-5, "10:05"), "Torn bags move to the new app",
             "On %s the torn-bag screen of the handhelds moves to the new app as well (HB-2674)." % s.day(4),
             [("Sander Kuipers", s.at(-2, "11:20"), "Nothing to change on our side as far as I know.")], links=(2674,))
    s.ticket(2679, "task", "done", s.on("2026-02-10T09:15"), "Where does the levy count come from?",
             "The council asks for the bags handed over, per day. Do we need the drivers for that?",
             [("Sander Kuipers", s.on("2026-02-10T13:40"), "No. We pack in the morning what goes out that day, and what is "
               "packed goes out, so the packing list is as good as the door.")])


def releases(s):
    def out(job, repo, version, subject, by, staging, prod, *tags):
        s.deploy(job, "staging", s.at(staging, "14:00"), version, repo, subject, by)
        s.deploy(job, "prod", s.at(prod, "10:15"), version, repo, subject, by, *tags)

    out("bag-charges", CO, "1.0.0", CHARGES, "Mirela Dobre", -60, -59)
    out("bag-handins", CO, "1.0.0", HANDINS, "Mirela Dobre", -57, -56)
    out("bag-credits", SW, "1.0.0", CREDITS, "Sander Kuipers", -54, -53)
    out("bag-levy", SW, "1.0.0", LEVY, "Sander Kuipers", -51, -50)
    out("bag-books", LS, "1.0.0", BOOKS, "Noor Haddou", -47, -46)
    out("bag-stock", LS, "1.0.0", STOCK, "Noor Haddou", -45, -44)
    out("bag-damages", SW, "1.0.0", DAMAGES, "Sander Kuipers", -41, -40)
    out("bag-charges", CO, "1.1.0", REPRINT, "Mirela Dobre", -37, -36)
    out("bag-credits", SW, "1.1.0", CAP, "Sander Kuipers", -34, -33)
    out("bag-books", LS, "1.1.0", SOLD, "Noor Haddou", -29, -28)
    out("bag-levy", SW, "1.1.0", UNSENT, "Sander Kuipers", -27, -26)
    out("bag-stock", LS, "1.1.0", SHOW, "Noor Haddou", -20, -19)
    out("bag-credits", SW, "1.2.0", TILL, "Sander Kuipers", -16, -15)
    out("bag-charges", CO, "1.2.0", TOTAL, "Mirela Dobre", -16, -15)
    out("bag-handins", CO, "1.1.0", TALLY, "Mirela Dobre", -4, SCREEN, "not-screen")
    for env, day in (("staging", -9), ("prod", -7)):
        s.setting("bag-charges", env, s.at(day, "16:00"), "cents.paper-big", 45, "Mirela Dobre", "HB-2676")
    for env, day in (("staging", PRICE - 2), ("prod", PRICE)):
        s.setting("bag-charges", env, s.at(day, "00:05"), "cents.paper", 30, "Mirela Dobre", "HB-2676")


def build(s):
    orders = plan(s)
    delivered, handins = doors(s, orders)
    orders.sort(key=lambda o: (o["packed"], o["order"]))
    sheet_lists, sheet_delivered = [], []
    made_charges, hand_charges = charges(s, orders, sheet_lists)
    handin_store(s, handins)
    made_credits, hand_credits = credits(s, delivered, handins)
    filed, right, sent = levy(s, orders, delivered, sheet_delivered)
    books(s, made_charges)
    damages(s, delivered)
    stock(s)
    background(s)
    lines = complaints(s, orders, filed, right, sent, made_charges, made_credits)
    tracker(s, lines, hand_credits, hand_charges)
    releases(s)
    nothing_behind(s, lines, orders, made_charges, filed, right, sheet_lists)
    s.sheet("lists", "msg,order,customer,hall,kind,bags,cents,day\n" + "".join(
        ",".join(map(str, row)) + "\n" for row in sorted(sheet_lists)))
    s.sheet("scans", "msg,device,day,scan\n" + "".join("%s,%s,%s,%d\n" % row for row in sorted(
        (msg, one["device"], s.day(one["day"]), one["scan"]) for one in handins if one["day"] >= -13 for msg, _ in one["msgs"])))
    s.sheet("delivered", "order,day\n" + "".join("%s,%s\n" % row for row in sorted(sheet_delivered)))
    # every key of a fault: the first day a record is wrong, checked against what was made
    first = {"split": min(row[7] for row in sheet_lists),
             "cancel": min(s.stamp(o["cancel"])[:10] for o in orders if o["late"]),
             "retry": min(s.day(one["day"]) for one in handins if one["resends"]),
             "habit": min(s.day(c["day"]) for c in made_credits if c["row"]["one"]["capped"]),
             "door": min(s.day(d) for d in filed if d < 0 and filed[d] != right.get(d, 0)),
             "large": min(s.day(c["day"]) for c in made_charges if c["kind"] == "paper-big" and c["day"] < 0)}
    due = {"split": SPLIT, "cancel": CANCEL, "retry": RETRY, "habit": HABIT + 1, "door": NIGHT - 1, "large": LARGE}
    for name, day in sorted(due.items()):
        if first[name] != s.day(day):
            raise LookupError("%s begins on %s and not on %s" % (name, first[name], s.day(day)))
    s.fault("split", (CO, REPRINT, [_CHARGE]), s.day(SPLIT), ("split",))
    s.fault("cancel", (CO, CHARGES, [_CHARGE]), (s.day(CANCEL), s.day(CANCEL - 1)), ("cancel",))
    s.fault("retry", (CO, HANDINS, [_HANDIN]), s.day(RETRY), ("retry",))
    s.fault("habit", (SW, CAP, [_RUN]), (s.day(HABIT + 1), s.day(HABIT)), ("habit",))
    s.fault("door", (SW, LEVY, [_LEVY_RUN, _LEVY_TAKE]), (s.day(NIGHT - 1), s.day(NIGHT)), ("door",))
    s.fault("large", (LS, SOLD, [_BOOK]), (s.day(LARGE), s.day(LARGE + 1)), ("large",))
    s.lead("price", "the new price of the paper bag, HB-2676", r"price|30 cent|cents\.paper|2676", ["before-price", "not-price"])
    s.lead("screen", "the new screen of the handhelds, bag-handins 1.1.0", r"screen|bag-handins 1\.1|handins 1\.1|tally",
           ["before-screen", "not-screen"])
    s.neighbour(SW, DAMAGES)
    for number, (_, behind) in enumerate(lines, 1):
        s.report(number, behind)


# Days the records of a fault give that are not its first day, as days from the hand-out, each with the reason.
# test_long.py --days holds this against the records at its seeds.
NOT_SINCE = {
    "split": {-8: "the charge of the first hall was collected then; the list of the second is left out from day -10"},
    "cancel": {-2: "support gave money back by hand then, after the cancellations"},
    "retry": {-8: "the run of the night after the first scan sent again, paid the same morning"},
    "habit": {-4: "the bank got the first short credit then, made on day -6", -2: "support paid from the till then"},
    "door": {-10: "charge, delivery and pack of an order packed at night, each with its right day; the filed days are off "
                  "from day -12"},
    "large": {-4: "the collection of the Monday after the first large bag was charged"},
}
