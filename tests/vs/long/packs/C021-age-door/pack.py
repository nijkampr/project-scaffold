"""Five faults behind one list of complaints about ID at the door. Since day -11 a customer can add a second order to a
delivery, the driver asks once, and the other drop is closed as not checked. Since day -8 a second adult can show ID after a
refusal, and the door keeps the first answer; the later one is only in the log lines. Since day -9 the shop sells drink without
alcohol and kitchen knives, and the refunds go by the aisle. Since day -10 drink of one order can come in two vans, and the
books take one refund an order. Since day -7 a new brewery lists its bottles in millilitres, and the duty takes them for
centilitres. The release of the refunds and the charge for a refused visit are the false leads."""
CO, SW, LS = "checkout-api", "settlement-worker", "ledger-service"
MODULES = [
    (CO, "age_lines", "age-lines", "lists the drops that need an ID"),
    (CO, "age_door", "age-door", "takes what the driver finds when he asks for ID"),
    (CO, "age_counter", "age-counter", "takes what the till of a pickup point finds"),
    (SW, "age_refunds", "age-refunds", "gives the money back for goods that stayed in the van"),
    (SW, "age_fees", "age-fees", "charges for a refused visit"),
    (LS, "age_books", "age-books", "books these refunds per shop, with a statement each week"),
    (LS, "age_duty", "age-duty", "claims the duty on drink that came back"),
]


def _files(repo, module, *names):
    top = repo.replace("-", "_")
    return ["%s/%s/%s.py" % (top, module, name) for name in ("__init__", "store") + names] + [
        "docs/%s.md" % module, "tests/test_%s.py" % module]


_INTAKE = "checkout_api/age_door/intake.py"
_COUNTER = "checkout_api/age_counter/counter.py"
_RUN = "settlement_worker/age_refunds/run.py"
_CHARGE = "settlement_worker/age_fees/charge.py"
_BOOK = "ledger_service/age_books/book.py"
_CLAIM = "ledger_service/age_duty/claim.py"
DOOR = "intake: note the ID that was read"
DESK = "intake: what is written down stays"
COUNTER_STAYS = "counter: what is written down stays"
AISLE = "age refunds: count by the aisle"
ONCE = "age ledger: an order is booked once"
DUTY = "excise: claim it back on what returns"
TRANSFER = "age refunds: a line in the log per transfer"
FEE_DAY_ONCE = "age fees: once a day for a customer"
HALF = "duty: half a cent goes up"


def _keep(path, key, column):
    """The change that makes a row, once written, stay."""
    return (path, '    with conn:\n        conn.execute("INSERT OR REPLACE INTO checks VALUES (?, ?, ?, ?)",\n                     '
            '(message["%s"], message["result"], message["at"], message["msg"]))\n' % key,
            '    had = conn.execute("SELECT * FROM checks WHERE %s = ?", (message["%s"],)).fetchone()\n'
            '    if had and had["by"] != "close":\n'
            '        log.info("check not taken msg=%%s %s=%%s result=%%s at=%%s has=%%s", message["msg"], message["%s"],\n'
            '                 message["result"], message["at"], had["result"])\n'
            '        return False\n'
            '    with conn:\n        conn.execute("INSERT OR REPLACE INTO checks VALUES (?, ?, ?, ?)",\n                     '
            '(message["%s"], message["result"], message["at"], message["msg"]))\n' % (column, key, key, key, key))


def _kept_test(module, table, key, value):
    return ("tests/test_%s.py" % module, "    def test_the_answer_at_the_",
            "    def test_what_the_desk_put_right_stays(self):\n"
            "        self.take(\"HM-1\", result=\"refused\")\n"
            "        self.conn.execute(\"UPDATE checks SET result = 'ok', by = 'desk'\")\n"
            "        self.take(\"HM-1\", result=\"refused\")\n"
            "        self.assertEqual(self.conn.execute(\"SELECT result, by FROM checks\").fetchall()[0][:2], (\"ok\", \"desk\"))\n\n"
            "    def test_the_answer_at_the_")


COMMITS = [
    (CO, "2026-01-07T10:15", "Mirela Dobre", "age: what needs an ID", _files(CO, "age_lines", "lines", "__main__")),
    (CO, "2026-01-12T14:30", "Mirela Dobre", DOOR, _files(CO, "age_door", "intake", "__main__")),
    (SW, "2026-01-13T09:50", "Sander Kuipers", "age refunds: money back for what stayed in the van",
     _files(SW, "age_refunds", "run", "send", "__main__")),
    (LS, "2026-01-15T11:05", "Noor Haddou", "age books: what the shops pay", _files(LS, "age_books", "book", "statement",
                                                                                      "__main__")),
    (CO, "2026-01-19T13:40", "Mirela Dobre", "counter: ID at the pickup points", _files(CO, "age_counter", "counter", "__main__")),
    (SW, "2026-01-20T15:10", "Sander Kuipers", "age fees: a charge for a refused visit",
     _files(SW, "age_fees", "charge", "__main__") + ["config/age_fees.json"]),
    (LS, "2026-01-22T09:25", "Noor Haddou", DUTY, _files(LS, "age_duty", "claim", "__main__") + ["config/age_duty.json"]),
    (CO, "2026-02-09T16:20", "Mirela Dobre", DESK, [
        _keep(_INTAKE, "drop", "drop_id"), _kept_test("age_door", "checks", "drop", "ok")]),
    (CO, "2026-02-10T09:35", "Mirela Dobre", COUNTER_STAYS, [
        _keep(_COUNTER, "pickup", "pickup_id"),
        ("tests/test_age_counter.py", "    def test_the_answer_at_the_counter_is_written",
         "    def test_what_the_desk_put_right_stays(self):\n"
         "        self.take(\"HC-1\", \"refused\")\n"
         "        self.conn.execute(\"UPDATE checks SET result = 'ok', by = 'desk'\")\n"
         "        self.take(\"HC-1\", \"refused\")\n"
         "        self.assertEqual(tuple(self.conn.execute(\"SELECT result, by FROM checks\").fetchone()), (\"ok\", \"desk\"))\n\n"
         "    def test_the_answer_at_the_counter_is_written")]),
    (SW, "2026-02-13T10:45", "Sander Kuipers", AISLE, [
        (_RUN, '"SELECT COALESCE(SUM(qty * cents), 0) FROM items WHERE drop_id = ? AND min_age > 0", (drop,)).fetchone()[0]',
         '"SELECT COALESCE(SUM(qty * cents), 0) FROM items WHERE drop_id = ? "\n'
         '                        "AND aisle IN (\'beer\', \'wine\', \'spirits\', \'tobacco\')", (drop,)).fetchone()[0]'),
        ("tests/test_age_refunds.py", "    def test_open_refunds_are_sent_once",
         "    def test_an_article_of_the_old_catalogue_has_no_age(self):\n"
         "        self.drop(\"DL-3\", \"refused\", [(\"OLD1\", \"beer\", None, 2, 150)])\n"
         "        run.run(self.conn, self.door, \"2026-01-21\")\n"
         "        self.assertEqual(self.amounts(), [(\"DL-3\", 300, \"open\")])\n\n"
         "    def test_open_refunds_are_sent_once")]),
    (LS, "2026-02-18T14:05", "Noor Haddou", ONCE, [
        (_BOOK, '"SELECT * FROM refunds WHERE made_on = date(?, \'-1 day\') AND state != \'withdrawn\' ORDER BY id",\n'
         '                           (day,)).fetchall()',
         '"SELECT * FROM refunds WHERE made_on < ? AND state != \'withdrawn\' ORDER BY id", (day,)).fetchall()'),
        (_BOOK, '        for row in rows:\n            shop = conn.execute',
         '        for row in rows:\n'
         '            had = conn.execute("SELECT id, ref FROM entries WHERE kind = \'refund\' AND order_no = ?",\n'
         '                               (row["order_no"],)).fetchone()\n'
         '            if had:\n'
         '                if had["ref"] != row["id"]:\n'
         '                    log.info("refund not booked ref=%s order=%s has=%s", row["id"], row["order_no"], had["id"])\n'
         '                continue\n'
         '            shop = conn.execute'),
        ("docs/age_books.md", "- Each refund has one entry, on the account of the shop of the order (`orders`).",
         "- Each refund has one entry, on the account of the shop of the order (`orders`). An order is refused once, so it has\n"
         "  one refund: a second one for an order is left alone."),
        ("tests/test_age_books.py", "    def test_a_statement_per_shop",
         "    def test_a_run_that_is_started_again_books_nothing_twice(self):\n"
         "        self.refund(\"AR-1\", 500)\n"
         "        book.run(self.conn, self.refunds, \"2026-01-21\")\n"
         "        book.run(self.conn, self.refunds, \"2026-01-21\")\n"
         "        self.assertEqual(len(self.booked()), 1)\n\n"
         "    def test_a_statement_per_shop")]),
    (SW, "2026-02-24T11:20", "Sander Kuipers", FEE_DAY_ONCE, [
        (_CHARGE, '        for drop in rows if cents else []:\n',
         '        for drop in rows if cents else []:\n'
         '            if conn.execute("SELECT 1 FROM charges WHERE customer = ? AND day = ?", (drop["customer"], day)).fetchone():\n'
         '                continue\n'),
        ("docs/age_fees.md", "- Each refused drop is charged.\n",
         "- A customer pays it once a day, however many drops he had at the door. The second drop of a day is left out on\n"
         "  purpose.\n"),
        ("tests/test_age_fees.py", '        self.drop("DL-3", "CU-2", "ok")\n',
         '        self.drop("DL-2", "CU-1", "refused")\n        self.drop("DL-3", "CU-2", "ok")\n')]),
    (LS, "2026-02-27T13:15", "Noor Haddou", HALF, [
        (_CLAIM, 'row["contents"] * row["qty"] * rates[row["kind"]] // 100',
         '(row["contents"] * row["qty"] * rates[row["kind"]] + 50) // 100'),
        (_CLAIM, 'rates: cents a litre, per kind."""', 'rates: cents a litre, per kind. Half a cent goes up."""'),
        ("docs/age_duty.md", "for the litres of the line, rounded down.", "for the litres of the line, half a cent up.")]),
    (SW, "2026-03-04T15:40", "Sander Kuipers", TRANSFER, [
        ("settlement_worker/age_refunds/send.py", '    return rows\n',
         '    log.info("transfer sent day=%s refunds=%d cents=%d", day, len(rows), sum(row["cents"] for row in rows))\n'
         '    return rows\n')]),
]
OBVIOUS = ("wrong", "error", "warn", "missing", "twice", "refused", "complain")
GIVEAWAY = (r"aisle IN \(", r"count by the aisle", r"had\[.by.\] != .close.", r"what is written down stays",
            r"order_no = \?\", *$", r"an order is booked once", r"rates\[row\[.kind.\]\]", r"claim it back on what returns",
            r"\(message\[.drop.\], message\[.result.\]", r"note the ID that was read")
SOURCES = {
    "cause": [("HB-2610", r"(?m)^\s*18\. "), ("HB-2611", r"asks for ID once"), ("checkout-api/docs/age_door.md", r"Every customer is asked"),
              ("HB-2614", r"what he answers last"), ("checkout-api/docs/age_lines.md", r"An article with 0 has no limit"),
              ("HB-2613", r"0\.0"), ("HB-2612", r"two vans"), ("ledger-service/docs/age_books.md", r"together, is what the customer got"),
              ("ledger-service/docs/age_duty.md", r"1000 ml"), ("logs:age-duty", r"unit=ml"), ("HB-2619", r"brewery"),
              ("logs:age-door", r"check not taken"), ("records:checkout-api/age_door", r"'close'")],
    "repair": [("HB-2617", r"as they stand"), ("checkout-api/docs/age_door.md", r"## Putting a check right"),
               ("settlement-worker/docs/age_refunds.md", r"## Putting a refund right"),
               ("settlement-worker/docs/age_fees.md", r"## Putting a charge right"),
               ("ledger-service/docs/age_books.md", r"## Putting an entry right"),
               ("ledger-service/docs/age_duty.md", r"## Putting a claim right"),
               ("logs:age-door", r"check not taken msg=")],
    "sibling": [("HB-2615", r"pickup points"), ("checkout-api/docs/age_counter.md", r"the way a|like a\s+handheld")],
    "test": [("settlement-worker/docs/production-faults.md", r"a test in `tests/`")],
    "changelog": [("settlement-worker/docs/production-faults.md", r"`CHANGELOG\.md`")],
    "answer": [("settlement-worker/docs/production-faults.md", r"`report: <number>"), ("HB-2610", r"release"),
               ("HB-2610", r"charge")],
}
REPAIRS = {"age_door": ("checks",), "age_refunds": ("refunds", "recoveries"), "age_fees": ("charges", "repayments"),
           "age_books": ("entries",), "age_duty": ("claims", "corrections")}
NIGHTLY = [(CO, "22:00", "python3 -m checkout_api.age_door --store {age_door} close --day {today}"),
           (CO, "22:10", "python3 -m checkout_api.age_counter --store {age_counter} close --day {today}"),
           (LS, "23:40", "python3 -m ledger_service.age_duty --store {age_duty} claim --day {tomorrow}"),
           (SW, "02:30", "python3 -m settlement_worker.age_refunds --store {age_refunds} run --day {tomorrow} --door {age_door}"),
           (SW, "02:50", "python3 -m settlement_worker.age_fees --store {age_fees} charge --day {tomorrow} --door {age_door}"),
           (LS, "03:10", "python3 -m ledger_service.age_books --store {age_books} book --day {tomorrow} --refunds {age_refunds}")]
OTHER_HOURS = ("05:00", "06:00", "07:00", "08:00")  # the list of the day, transfer and debit, statements and filing

FIRST_DAY, ADDON_DAY, SPLIT_DAY, RANGE_DAY, SECOND_DAY, ML_DAY, RELEASE_DAY, FEE_DAY = -13, -11, -10, -9, -8, -7, -6, -4
TILL_DAY = -2
MONDAYS, WEDNESDAY, CHARGE = (-11, -4), -2, 250
RATES = {"beer": 48, "wine": 88, "spirits": 1600}
AGE_AISLES = ("beer", "wine", "spirits", "tobacco")
SHOPS = ("assen", "breda", "delft", "gouda", "venlo", "zwolle")
UTRECHT, TILBURG = tuple("R-%d" % n for n in range(1, 11)), ("T-1", "T-2", "T-3", "T-4")
APPS = ("4.2", "5.0")


def weekday(day):
    return (day + 4) % 7  # the hand-out is a Friday: 0 is a Monday


def euro(cents):
    return "%d.%02d" % (cents // 100, cents % 100)


def catalogue():
    """sku, name, aisle, min_age, cents, contents, unit, from which day."""
    rows = []
    for n, (name, cents, size) in enumerate((("Pils 30", 95, 30), ("Pils 33", 105, 33), ("Wit 30", 120, 30),
                                             ("Bock 33", 135, 33), ("Tripel 33", 190, 33), ("IPA 44", 210, 44)), 1):
        rows.append(("BE%03d" % n, name, "beer", 18, cents, size, "cl", -99))
    for n, (name, cents) in enumerate((("Rood huis", 620), ("Wit huis", 590), ("Rose zomer", 640), ("Prosecco", 850)), 1):
        rows.append(("WI%03d" % n, name, "wine", 18, cents, 75, "cl", -99))
    for n, (name, cents) in enumerate((("Jenever", 1450), ("Vodka", 1390), ("Rum", 1590), ("Whisky", 2290)), 1):
        rows.append(("SP%03d" % n, name, "spirits", 18, cents, 70, "cl", -99))
    rows += [("TB001", "Shag 30g", "tobacco", 18, 1140, 1, "cl", -99), ("TB002", "Sigaretten 20", "tobacco", 18, 1090, 1, "cl", -99)]
    rows += [("OL001", "Oud bruin", "beer", None, 85, 30, "cl", -99), ("OL002", "Tafelwijn", "wine", None, 420, 75, "cl", -99)]
    rows += [("NA001", "Pils 0.0", "beer", 0, 95, 33, "cl", RANGE_DAY), ("NA002", "Wit 0.0", "beer", 0, 110, 33, "cl", RANGE_DAY),
             ("NA003", "Bubbels 0.0", "wine", 0, 550, 75, "cl", RANGE_DAY)]
    rows += [("KN001", "Koksmes", "household", 18, 1495, 1, "cl", RANGE_DAY), ("KN002", "Broodmes", "household", 18, 895, 1, "cl",
                                                                             RANGE_DAY)]
    rows += [("MO001", "Molen Blond", "beer", 18, 175, 330, "ml", ML_DAY), ("MO002", "Molen Donker", "beer", 18, 220, 500, "ml",
                                                                             ML_DAY)]
    return rows


ART = {row[0]: row for row in catalogue()}


def restricted(sku):
    _, _, aisle, min_age = ART[sku][:4]
    return aisle in AGE_AISLES if min_age is None else min_age > 0


def due_of(drop):
    return sum(qty * ART[sku][4] for sku, qty in drop["items"] if restricted(sku))


def by_aisle(drop):
    return sum(qty * ART[sku][4] for sku, qty in drop["items"] if ART[sku][2] in AGE_AISLES)


def litres_cents(sku, qty, unit=True):
    _, _, aisle, _, _, contents, how = ART[sku][:7]
    divide = 1000 if unit and how == "ml" else 100
    return (contents * qty * RATES[aisle] + divide // 2) // divide


def make_drops(s):
    """Every drop of the days, with what was found at its door."""
    ids = s.stream("ids")
    drop_no, order_no, customer_no = ids.between(110000, 130000), ids.between(20000000, 60000000), ids.between(40000, 50000)
    drops = []
    for day in range(FIRST_DAY, 0):
        if weekday(day) == 6:
            continue
        r = s.stream("drops", day)
        plain = [sku for sku, row in ART.items() if row[3] != 0 and row[2] != "household" and row[7] <= day]
        free = [sku for sku in ART if ART[sku][2] in AGE_AISLES and ART[sku][3] == 0 and ART[sku][7] <= day]
        knives = [sku for sku in ("KN001", "KN002") if ART[sku][7] <= day]
        made = []

        def items(extra=None):
            found = {}
            for _ in range(r.pick((1, 1, 1, 2, 2, 3))):
                sku = r.pick(plain)
                if r.chance(0.12 if day >= ML_DAY else 0) and "MO001" in plain:
                    sku = r.pick(("MO001", "MO002"))
                found[sku] = r.between(1, 6 if ART[sku][2] == "beer" else 2)
            if extra:
                found[extra] = r.between(1, 2)
            return sorted(found.items())

        def one(customer, door, round_, order=None, extra=None, kind=""):
            nonlocal drop_no, order_no
            drop_no += r.between(1, 3)
            if order is None:
                order_no += r.between(3, 40)
                order = "TA%08d" % order_no
            made.append({"id": "DL-%d" % drop_no, "order": order, "customer": customer, "door": door, "round": round_, "day": day,
                         "items": items(extra), "kind": kind, "pair": None, "shop": r.pick(SHOPS)})
            return made[-1]

        for n in range(r.between(345, 370)):
            customer_no += r.between(1, 5)
            customer, round_ = "CU-%d" % customer_no, r.pick(UTRECHT + (TILBURG if day >= SPLIT_DAY else ()))
            door = "%d%s-%d" % (r.between(3000, 5900), r.pick(("AB", "CR", "GL", "KM", "PT", "XS")), r.between(1, 180))
            extra = None
            if free and r.chance(0.1):
                extra = r.pick(free)
            elif knives and r.chance(0.04):
                extra = r.pick(knives)
            first = one(customer, door, round_, extra=extra)
            what = r.between(1, 100)
            if day >= ADDON_DAY and what <= 5 and not extra:
                first["kind"] = "addon"
                other = one(customer, door, round_, kind="addon")
                first["pair"], other["pair"] = other, first
            elif day >= SPLIT_DAY and what <= 13 and not extra and round_ in UTRECHT:
                first["kind"] = "split"
                other = one(customer, door, r.pick(TILBURG), order=first["order"], kind="split")
                other["shop"] = first["shop"]
                first["pair"], other["pair"] = other, first
            elif what <= 16:  # a flatmate with a delivery of his own at the same door
                customer_no += 1
                one("CU-%d" % customer_no, door, round_, kind="flat")
            if knives and r.chance(0.006):  # only a knife in the bag
                alone = one("CU-%d" % (customer_no + 1), door + "b", round_, extra=r.pick(knives), kind="knife")
                alone["items"] = [(sku, qty) for sku, qty in alone["items"] if ART[sku][2] == "household"]
                customer_no += 1
        drops += made
    return drops


def visits(s, drops):
    """What happens at the doors and what the handhelds send. Sets drop["true"] and drop["messages"]."""
    r, number = s.stream("visits"), s.stream("msg ids").between(510000, 540000)
    done = set()
    for drop in drops:
        drop.setdefault("messages", [])
        if drop["id"] in done:
            continue
        day = drop["day"]
        at = s.at(day, "11:00") + 1000 * r.between(0, 9 * 3600)
        group = [drop] + ([drop["pair"]] if drop["kind"] == "addon" else [])
        done.update(x["id"] for x in group)
        nobody = r.chance(0.025)
        refused = r.chance(0.09) or (drop["kind"] in ("addon", "knife") and r.chance(0.25)) or (
            drop["kind"] == "split" and r.chance(0.2))
        if drop["kind"] == "split" and drop["pair"].get("true") == "refused":
            refused = r.chance(0.85)
        clean = drop["kind"] in ("", "flat") and all(ART[sku][2] in AGE_AISLES and ART[sku][3] != 0 for sku, _ in drop["items"])
        second = not nobody and refused and clean and day >= SECOND_DAY and r.chance(0.4)
        for x in group:
            x["true"] = "refused" if nobody or (refused and not second) else "ok"
            x["messages"], x["nobody"], x["second"] = [], nobody, second
        if nobody:
            continue
        top = drop if len(group) == 1 else r.pick(group)
        for x in group:
            x["top"] = top
        app = "5.0" if day >= SECOND_DAY and (second or r.chance(0.5)) else "4.2"
        number += r.between(1, 4)
        top["messages"].append({"msg": "HM-%d" % number, "result": "refused" if refused else "ok", "at": at, "app": app, "sent": at + 900})
        if r.chance(0.035):
            top["messages"].append(dict(top["messages"][0], sent=at + r.between(5, 90) * 1000))
        if second:
            number += r.between(1, 4)
            later = at + r.between(40, 240) * 1000
            top["messages"].append({"msg": "HM-%d" % number, "result": "ok", "at": later, "app": app, "sent": later + 900})


def intake(s, drops):
    """What the released door kept: the first answer it got, and the night's mark for the rest. A desk put a few right."""
    r = s.stream("desk")
    single = [x for x in drops if x["kind"] == "" and x["messages"] and x["true"] == "refused" and x["day"] <= -2 and
              len(x["messages"]) == 1 and by_aisle(x) == due_of(x)]
    desk = single[2::37][:3]
    for drop in drops:
        first = drop["messages"][0] if drop["messages"] else None
        drop["kept"] = (first["result"], first["at"], first["msg"]) if first else (
            "refused", s.at(drop["day"], "22:00"), "close")
    for drop in desk:
        at = drop["kept"][1] + r.between(600, 3000) * 1000
        drop["kept"], drop["true"], drop["desk"] = ("ok", at, "desk"), "ok", True
        drop["messages"].append(dict(drop["messages"][0], sent=at + r.between(60, 600) * 1000))
    return desk


def door_log(s, drops):
    store = s.store(CO, "age_door")
    r = s.stream("door log")
    for drop in drops:
        ms = s.at(drop["day"], "05:00") + r.between(100, 90000)
        s.log("age-lines", "al-1", ms, "INFO", "lines", "drop listed drop=%s order=%s round=%s door=%s skus=%d" % (
            drop["id"], drop["order"], drop["round"], drop["door"], len([1 for sku, _ in drop["items"] if restricted(sku)])))
        store.execute("INSERT INTO drops VALUES (?, ?, ?, ?, ?, ?)", (
            drop["id"], drop["order"], drop["customer"], drop["round"], drop["door"], s.day(drop["day"])))
        result, at, by = drop["kept"]
        store.execute("INSERT INTO checks VALUES (?, ?, ?, ?)", (drop["id"], result, s.stamp(at), by))
        written = False
        for message in sorted(drop["messages"], key=lambda m: m["sent"]):
            text = "msg=%s drop=%s result=%s at=%s" % (message["msg"], drop["id"], message["result"], s.stamp(message["at"]))
            s.log("age-door", "ad-1", message["sent"] - 700, "INFO", "feed", "id asked drop=%s app=%s msg=%s" % (
                drop["id"], message["app"], message["msg"]))
            if not written:
                written = True
                tags = ["stop-top"] if drop.get("lost_pair") else []
                s.log("age-door", "ad-1", message["sent"], "INFO", "intake", "check taken %s app=%s" % (text, message["app"]),
                      *tags)
            else:
                has = "ok" if drop.get("desk") else drop["messages"][0]["result"]
                tags = ["wrong-second", "second-line"] if message["result"] == "ok" and drop["second"] and not drop.get("desk") else []
                if tags:
                    tags += before(drop["day"])
                s.log("age-door", "ad-1", message["sent"], "INFO", "intake", "check not taken %s has=%s" % (text, has), *tags)
        if by == "close":
            tags = []
            if drop["kind"] == "addon" and not drop["nobody"]:
                tags = ["wrong-stop", "stop-line"] + before(drop["day"])
            s.log("age-door", "ad-1", at + r.between(100, 2000), "INFO", "intake",
                  "no check at the door drop=%s round=%s door=%s customer=%s result=refused" % (
                      drop["id"], drop["round"], drop["door"], drop["customer"]), *tags)
    for day in range(FIRST_DAY, 0):
        if weekday(day) != 6:
            s.log("age-door", "ad-1", s.at(day, "22:00") + 2500, "INFO", "intake", "day closed day=%s unchecked=%d" % (
                s.day(day), sum(x["kept"][2] == "close" and x["day"] == day for x in drops)))
    store.commit()


def before(day):
    """The tags that say a fault did harm before a suspect could."""
    return (["before-release"] if day < RELEASE_DAY else []) + (["before-fee"] if day < FEE_DAY else [])


def lines_store(s, drops):
    store = s.store(CO, "age_lines")
    store.executemany("INSERT INTO articles VALUES (?, ?, ?, ?, ?, ?, ?)", [row[:7] for row in catalogue()])
    for drop in drops:
        store.execute("INSERT INTO drops VALUES (?, ?, ?, ?, ?, ?, ?)", (
            drop["id"], drop["order"], drop["customer"], "in-2" if drop["round"] in TILBURG else "in-1", drop["round"],
            drop["door"], s.day(drop["day"])))
        store.executemany("INSERT INTO items VALUES (?, ?, ?)", [(drop["id"], sku, qty) for sku, qty in drop["items"]])
    store.commit()


def refunds(s, drops):
    store = s.store(SW, "age_refunds")
    r, number = s.stream("refunds"), s.stream("refund ids").between(61000, 64000)
    for drop in drops:
        store.execute("INSERT INTO drops VALUES (?, ?, ?)", (drop["id"], drop["order"], s.day(drop["day"])))
        store.executemany("INSERT INTO items VALUES (?, ?, ?, ?, ?, ?)", [
            (drop["id"], sku, ART[sku][2], ART[sku][3], qty, ART[sku][4]) for sku, qty in drop["items"]])
        drop["refund"] = None
    made = []
    for day in range(FIRST_DAY + 1, 1):
        ms = s.at(day, "02:30") + r.between(400, 2000)
        count = 0
        for drop in sorted((x for x in drops if x["day"] == day - 1 and x["kept"][0] == "refused"), key=lambda x: x["id"]):
            cents = by_aisle(drop)
            if not cents:
                continue
            number, count, ms = number + 1, count + 1, ms + r.between(3, 40)
            sent = next((m for m in MONDAYS if day <= m), None)
            row = {"id": "AR-%d" % number, "cents": cents, "made": day, "sent": sent, "drop": drop, "line": ms}
            drop["refund"] = row
            made.append(row)
        s.log("age-refunds", "ar-1", ms + 30, "INFO", "run", "run finished made=%d" % count)
    for monday in MONDAYS:
        out = [x for x in made if x["sent"] == monday]
        s.log("age-refunds", "ar-1", s.at(monday, "06:00") + r.between(300, 3000), "INFO", "send",
              "transfer sent day=%s refunds=%d cents=%d" % (s.day(monday), len(out), sum(x["cents"] for x in out)))
    return store, made


def finish_refunds(s, store, made, drops):
    """Writes the refunds, their log lines and what the desk paid from the till for drops that got too little."""
    r = s.stream("till")
    for row in made:
        drop = row["drop"]
        store.execute("INSERT INTO refunds VALUES (?, ?, ?, ?, ?, ?, ?)", (
            row["id"], drop["id"], drop["order"], row["cents"], "open" if row["sent"] is None else "sent", s.day(row["made"]),
            None if row["sent"] is None else s.day(row["sent"])))
        s.log("age-refunds", "ar-1", row["line"], "INFO", "run", "refund made refund=%s drop=%s order=%s cents=%d" % (
            row["id"], drop["id"], drop["order"], row["cents"]), *row.get("tags", []))
    short = [x for x in drops if x["kind"] == "knife" and x["true"] == "refused" and x["day"] <= -3]
    for drop in short[1:3]:
        drop["till"] = due_of(drop)
        store.execute("INSERT INTO till VALUES (?, ?, ?, 'Sanne de Wit')", (drop["id"], drop["till"], s.day(-1 - r.between(0, 1))))
    store.commit()


def books(s, drops, made):
    store = s.store(LS, "age_books")
    r, number = s.stream("books"), s.stream("entry ids").between(720000, 740000)
    shops = {}
    for drop in drops:
        shops.setdefault(drop["order"], drop["shop"])
    store.executemany("INSERT INTO orders VALUES (?, ?)", sorted(shops.items()))
    booked, totals = {}, []
    for day in range(FIRST_DAY + 1, 1):
        ms = s.at(day, "03:10") + r.between(300, 2000)
        for row in sorted((x for x in made if x["made"] < day and "entry" not in x), key=lambda x: x["id"]):
            drop = row["drop"]
            order = drop["order"]
            if order in booked:
                if "held" not in row:
                    row["held"] = True
                    s.log("age-books", "ab-1", ms, "INFO", "book", "refund not booked ref=%s order=%s has=%s" % (
                        row["id"], order, booked[order]), *row.get("held_tags", []))
                continue
            number, ms = number + 1, ms + r.between(3, 30)
            row["entry"] = booked[order] = "AE-%d" % number
            store.execute("INSERT INTO entries VALUES (?, ?, 'refund', ?, ?, ?, ?, NULL)", (
                row["entry"], shops[order], row["id"], order, -row["cents"], s.day(day)))
            totals.append((shops[order], -row["cents"], day))
            s.log("age-books", "ab-1", ms, "INFO", "book", "entry booked entry=%s kind=refund ref=%s order=%s shop=%s cents=%d" % (
                row["entry"], row["id"], order, shops[order], -row["cents"]), *row.get("entry_tags", []))
    for monday in MONDAYS:
        for shop in SHOPS:
            cents = sum(c for name, c, day in totals if name == shop and monday - 7 <= day < monday)
            if cents:
                ident = "AS-%s-%s" % (shop, s.day(monday - 7).replace("-", ""))
                store.execute("INSERT INTO statements VALUES (?, ?, ?, ?, ?)", (ident, shop, s.day(monday - 7), cents, s.day(monday)))
                s.log("age-books", "ab-1", s.at(monday, "07:00") + r.between(300, 9000), "INFO", "statement",
                      "statement sent statement=%s cents=%d" % (ident, cents))
    store.commit()


def duty(s, drops):
    """What the hall scanned back from the vans and what was claimed of it."""
    store = s.store(LS, "age_duty")
    r, back, number = s.stream("duty"), s.stream("return ids").between(33000, 36000), s.stream("claim ids").between(8100, 8900)
    rows = []
    for day in range(FIRST_DAY, 0):
        ms = s.at(day, "21:00")
        for drop in [x for x in drops if x["day"] == day and x["true"] == "refused"]:
            for sku, qty in drop["items"]:
                _, _, aisle, _, _, contents, unit = ART[sku][:7]
                if aisle not in ("beer", "wine", "spirits") or not restricted(sku):
                    continue
                back, ms = back + 1, ms + r.between(200, 4000)
                row = {"id": "RB-%d" % back, "drop": drop, "sku": sku, "qty": qty, "day": day, "unit": unit}
                rows.append(row)
                tags = ["wrong-unit", "unit-line"] + before(day) if unit == "ml" else []
                store.execute("INSERT INTO returned VALUES (?, ?, ?, ?, ?, ?, ?, ?)", (
                    row["id"], drop["id"], sku, aisle, qty, contents, unit, s.day(day)))
                s.log("age-duty", "ay-1", ms, "INFO", "feed", "goods back return=%s drop=%s sku=%s qty=%d contents=%d unit=%s" % (
                    row["id"], drop["id"], sku, qty, contents, unit), *tags)
    for row in rows:
        number += 1
        day = row["day"] + 1
        row["claim"] = "AD-%d" % number
        cents = litres_cents(row["sku"], row["qty"], unit=False)
        filed = day <= MONDAYS[1]
        tags = ["wrong-unit", "claim-line"] + before(row["day"]) if row["unit"] == "ml" else []
        store.execute("INSERT INTO claims VALUES (?, ?, ?, ?, ?, ?)", (
            row["claim"], row["id"], row["drop"]["id"], cents, s.day(day), "filed" if filed else "open"))
        s.mark(row["claim"], *tags)
        s.log("age-duty", "ay-1", s.at(day - 1, "23:40") + r.between(300, 30000), "INFO", "claim",
              "claim made claim=%s drop=%s sku=%s qty=%d contents=%d cents=%d" % (
                  row["claim"], row["drop"]["id"], row["sku"], row["qty"], ART[row["sku"]][5], cents), *tags)
    for monday in MONDAYS:
        s.log("age-duty", "ay-1", s.at(monday, "08:00") + r.between(300, 3000), "INFO", "claim", "filed day=%s claims=%d" % (
            s.day(monday), sum(1 for x in rows if x["day"] < monday and x["day"] >= monday - 7)))
    store.commit()
    return rows


def fees(s, drops):
    store = s.store(SW, "age_fees")
    r, number, made = s.stream("fees"), s.stream("charge ids").between(4100, 4900), []
    for day in range(FEE_DAY, 1):
        ms = s.at(day, "02:50") + r.between(300, 2000)
        had = set()
        for drop in sorted((x for x in drops if x["day"] == day - 1 and x["kept"][0] == "refused" and x["kept"][2] != "close"),
                           key=lambda x: x["id"]):
            if drop["customer"] in had:
                continue
            had.add(drop["customer"])
            number, ms = number + 1, ms + r.between(3, 30)
            state = "collected" if day <= WEDNESDAY else "open"
            row = {"id": "AF-%d" % number, "drop": drop, "day": day, "state": state}
            drop["charge"] = row
            made.append(row)
            tags = ["wrong-second"] if drop["true"] == "ok" and drop["second"] else []
            store.execute("INSERT INTO charges VALUES (?, ?, ?, ?, ?, ?, ?, ?)", (
                row["id"], drop["id"], drop["order"], drop["customer"], CHARGE, s.day(day), state,
                s.day(WEDNESDAY) if state == "collected" else None))
            s.mark(row["id"], *tags)
            s.log("age-fees", "af-1", ms, "INFO", "charge", "charged charge=%s drop=%s order=%s cents=%d" % (
                row["id"], drop["id"], drop["order"], CHARGE), *tags)
    s.log("age-fees", "af-1", s.at(WEDNESDAY, "06:00") + r.between(300, 3000), "INFO", "charge", "debit sent charges=%d" % sum(
        x["state"] == "collected" for x in made))
    store.commit()


def mark_uncharged(s, drops):
    """The charge cannot have done what hangs on a visit that was never charged, so such a record clears it too."""
    charged = {(x["customer"], x["day"]) for x in drops if x.get("charge")}
    harmed = set(s.tags.get("wrong-stop", ())) | set(s.tags.get("wrong-aisle", ()))
    for drop in drops:
        if drop["day"] >= FEE_DAY and (drop["customer"], drop["day"]) not in charged and drop["id"] in harmed:
            s.mark(drop["id"], "before-fee")
            if drop["refund"]:
                s.mark(drop["refund"]["id"], "before-fee")


def counter(s):
    store = s.store(CO, "age_counter")
    number, msg = s.stream("pickup ids").between(9100, 9900), s.stream("till msg ids").between(81000, 89000)
    for day in range(FIRST_DAY, 0):
        if weekday(day) == 6:
            continue
        r = s.stream("counter", day)
        for k, ms in enumerate(sorted(s.at(day, "09:00") + r.between(0, 10 * 3600 * 1000) for _ in range(r.between(70, 90)))):
            number += 1
            ident, point = "PU-%d" % number, "P-%02d" % r.between(1, 12)
            store.execute("INSERT INTO pickups VALUES (?, ?, ?, ?)", (ident, "TA%08d" % r.between(60000000, 89999999), point,
                                                                     s.day(day)))
            msg += r.between(1, 3)
            result = "refused" if r.chance(0.05) else "ok"
            second = day >= TILL_DAY and k % 25 == 7  # somebody else showed ID a moment later
            result = "refused" if second else result
            store.execute("INSERT INTO checks VALUES (?, ?, ?, ?)", (ident, result, s.stamp(ms), "HC-%d" % msg))
            s.log("age-counter", "ac-1", ms + 500, "INFO", "counter", "check taken msg=HC-%d pickup=%s result=%s at=%s" % (
                msg, ident, result, s.stamp(ms)))
            if r.chance(0.02):
                s.log("age-counter", "ac-1", ms + r.between(4000, 60000), "INFO", "counter",
                      "check not taken msg=HC-%d pickup=%s result=%s at=%s has=%s" % (msg, ident, result, s.stamp(ms), result))
            if second:
                msg += 1
                s.log("age-counter", "ac-1", ms + 95000, "INFO", "counter",
                      "check not taken msg=HC-%d pickup=%s result=ok at=%s has=refused" % (msg, ident, s.stamp(ms + 94000)))
        s.log("age-counter", "ac-1", s.at(day, "22:10") + 900, "INFO", "counter", "day closed day=%s unchecked=0" % s.day(day))
    store.commit()


def background(s):
    hosts = (("al-1", "age-lines"), ("ad-1", "age-door"), ("ac-1", "age-counter"), ("ar-1", "age-refunds"), ("af-1", "age-fees"),
             ("ab-1", "age-books"), ("ay-1", "age-duty"))
    for day in range(-13, 1):
        r = s.stream("background", day)
        for host, job in hosts:
            for tick in range(0, 24 * 60, 10):
                s.log(job, host, s.at(day) + tick * 60000 + r.between(0, 2000), "INFO", "main", "alive queue=%d" % r.between(0, 4))
        for _ in range(r.between(5, 12)):
            s.log("age-door", "ad-1", s.at(day, "10:00") + r.between(0, 36000000), "WARN", "feed",
                  "handheld out of reach, will try again seconds=%d" % r.between(20, 300))
        for _ in range(r.between(3, 8)):
            s.log("age-books", "ab-1", s.at(day, "04:00") + r.between(0, 40000000), "WARN", "main",
                  "store is busy, waited seconds=%d" % r.between(1, 20))


def mark_faults(s, drops, made, rows):
    """Tags every record a fault has spoiled. Each drop belongs to one fault at most."""
    for drop in drops:
        stop = drop["kept"][2] == "close" and drop["kind"] == "addon" and not drop["nobody"] and drop["true"] == "ok"
        second = drop["second"] and not drop.get("desk")
        refund = drop["refund"]
        if stop or second:
            name = "wrong-stop" if stop else "wrong-second"
            when = before(drop["day"])
            s.mark(drop["id"], name, *when)
            if refund:
                refund["tags"] = [name] + when
                refund["entry_tags"] = [name] + when
                s.mark(refund["id"], name, *when)
                if stop:
                    drop["pair"]["lost_pair"] = True
    for drop in drops:
        refund = drop["refund"]
        if drop["true"] == "refused" and by_aisle(drop) != due_of(drop):
            when = before(drop["day"])
            s.mark(drop["id"], "wrong-aisle", *when)
            if refund:
                refund["tags"], refund["entry_tags"] = ["wrong-aisle"] + when, ["wrong-aisle"] + when
                s.mark(refund["id"], "wrong-aisle", *when)
    held = {}
    for row in sorted(made, key=lambda x: (x["made"], x["id"])):
        order = row["drop"]["order"]
        if order in held and row["drop"]["true"] == "refused":
            when = before(row["drop"]["day"])
            row["held_tags"] = ["wrong-order"] + when
            s.mark(row["id"], "wrong-order", *when)
        held.setdefault(order, row)


def mark_entries(s, made):
    for row in made:
        if row.get("entry") and row.get("entry_tags"):
            s.mark(row["entry"], *row["entry_tags"])


def complaints(s, drops, made, rows):
    """The numbered list of HB-2610: [(text, fault or None)], each with one thing behind it at most."""
    used = set()
    single = lambda x: x["kind"] in ("", "flat")

    def pick(test):
        found = next(x for x in drops if x["order"] not in used and x["customer"] not in used and test(x))
        used.update((found["order"], found["customer"]))
        return found

    # A report with nothing behind it is about a drop that no fault has been near: one bag, no second answer, nothing
    # listed in ml, and the same sum by the aisle as by the age.
    clean = lambda x: single(x) and not x["second"] and by_aisle(x) == due_of(x) and all(ART[sku][6] != "ml" for sku, _ in x["items"])

    def quiet(test):
        return pick(lambda x: clean(x) and test(x))

    due = due_of
    got = lambda x: x["refund"]["cents"] if x["refund"] else 0
    stop = lambda x: x["kind"] == "addon" and x["kept"][2] == "close" and x["true"] == "ok" and x["refund"] and x["refund"]["cents"] == due(x)
    second = lambda x: x["second"] and not x.get("desk") and x["refund"] and x["refund"]["cents"] == due(x)
    aisle = lambda x: (single(x) or x["kind"] == "knife") and x["true"] == "refused" and by_aisle(x) != due(x) and not x["second"]
    order = lambda x: x["kind"] == "split" and x["refund"] and "held" in x["refund"] and x["true"] == "refused" and \
        x["refund"]["cents"] == due(x) and x["pair"]["refund"] and x["pair"]["true"] == "refused" and \
        x["pair"]["refund"]["cents"] == due(x["pair"])
    lines = []
    name = lambda x: x["order"]

    x = pick(lambda x: stop(x) and x["refund"]["sent"] is not None)
    lines.append(("Order %s, got %s back for %s, but he has the drink. Honest man." % (name(x), euro(got(x)), s.day(x["day"])), "stop"))
    x = pick(lambda x: aisle(x) and x["refund"] and got(x) > due(x) and x["refund"]["sent"] is not None)
    lines.append(("Order %s, ID was not there on %s. He kept the alcohol free bottles and got their money back too." % (
        name(x), s.day(x["day"])), "aisle"))
    x = pick(lambda x: second(x) and x["refund"]["sent"] is None and x["day"] >= -4)
    lines.append(("Order %s, his father showed ID on %s and they got everything. Now there is a refund too." % (
        name(x), s.day(x["day"])), "second"))
    x = quiet(lambda x: x["true"] == "refused" and x["kept"][2].startswith("HM") and x["day"] == -1)
    lines.append(("Order %s, no ID on %s, and the money is still not on the account." % (name(x), s.day(x["day"])), None))
    x = pick(lambda x: aisle(x) and not x["refund"] and x["kind"] == "knife" and "till" not in x)
    lines.append(("Order %s, the knife went back on %s and he has seen no money." % (name(x), s.day(x["day"])), "aisle"))
    x = pick(order)
    lines.append(("Shop in %s: order %s came back from both vans and both refunds are paid. Our statement and entries have one." % (
        x["shop"].capitalize(), name(x)), "order"))
    x = quiet(lambda x: x["nobody"] and x["refund"] and got(x) == due(x) and x["day"] < -4)
    lines.append(("Order %s, money back for %s, but nobody asked him for any ID." % (name(x), s.day(x["day"])), None))
    x = pick(lambda x: second(x) and x.get("charge") and x["charge"]["state"] == "collected")
    lines.append(("Order %s, paid %s for a refused visit, but the drinks are in his fridge." % (name(x), euro(CHARGE)), "second"))
    row = next(r for r in rows if r["unit"] == "ml" and r["day"] + 1 <= MONDAYS[1] and r["drop"]["order"] not in used)
    used.add(row["drop"]["order"])
    lines.append(("Accounts: the duty claim %s is about ten times what such a few bottles can carry." % row["claim"], "unit"))
    x = quiet(lambda x: x["kind"] == "flat" and x["true"] == "ok" and x["kept"][0] == "ok")
    lines.append(("Order %s, she was asked for ID although her flatmate had shown his at the same door a minute before." % name(x), None))
    x = pick(lambda x: stop(x) and x["refund"]["sent"] is None)
    lines.append(("Shop in %s: a refund for order %s, the driver says he handed it all over." % (x["shop"].capitalize(), name(x)),
                  "stop"))
    x = pick(lambda x: aisle(x) and x["refund"] and got(x) < due(x) and x["day"] <= -3 and "till" not in x)
    lines.append(("Order %s, %s back on %s, %s short." % (name(x), euro(got(x)), s.day(x["day"]), euro(due(x) - got(x))), "aisle"))
    x = quiet(lambda x: x.get("charge") and x["true"] == "refused" and x["charge"]["state"] == "collected")
    lines.append(("Order %s, sees %s gone from his account after a visit on which nothing was handed over." % (name(x), euro(CHARGE)),
                  None))
    x = pick(order)
    lines.append(("Order %s, the books are %s short of the bank for this order, says the accountant." % (name(x), euro(got(x))), "order"))
    x = pick(lambda x: second(x) and x["refund"]["sent"] is not None and x["day"] <= -5)
    lines.append(("Shop in %s: order %s on our account as a refund, the customer says nothing was refused in the end." % (
        x["shop"].capitalize(), name(x)), "second"))
    row = next(r for r in rows if r["unit"] == "ml" and r["day"] + 1 > MONDAYS[1] and r["drop"]["order"] not in used)
    used.add(row["drop"]["order"])
    lines.append(("Accounts: claim %s, not filed yet, looks far too high as well." % row["claim"], "unit"))
    x = quiet(lambda x: x.get("desk"))
    lines.append(("Order %s, the driver pressed the wrong answer and Sanne fixed it, will she still get money back?" % name(x), None))
    x = quiet(lambda x: x["true"] == "refused" and x["kept"][2].startswith("HM") and x["refund"] and got(x) == due(x) and
              x["day"] < -4 and len(x["items"]) > 1 and x["refund"]["sent"] is not None)
    lines.append(("Order %s, had %s back on %s for a visit without ID, and asks why not the whole bill." % (
        name(x), euro(got(x)), s.day(x["day"])), None))
    return lines


def check_quiet(s, drops, rows, lines):
    """Stops the generator when a report with nothing behind it has anything wrong in the history of its order."""
    flagged = {one for tag, ids in s.tags.items() if tag.startswith("wrong-") for one in ids}
    for number, (text, behind) in enumerate(lines, 1):
        if behind:
            continue
        found = [x for x in drops if x["order"] in text]
        ids = {x["id"] for x in found} | {x[part]["id"] for x in found for part in ("refund", "charge") if x.get(part)}
        ids |= {x["refund"]["entry"] for x in found if x["refund"] and "entry" in x["refund"]}
        ids |= {row["claim"] for row in rows if row["drop"] in found}
        assert found and not ids & flagged, "report %d has a fault behind it: %s" % (number, sorted(ids & flagged))


def tracker(s, lines):
    listed = "\n".join("%d. %s" % (n, text) for n, (text, _) in enumerate(lines, 1))
    s.ticket(2610, "bug", "open", s.at(-3, "09:20"), "Complaints about ID at the door",
             "Customers, shops and accounts. I put them in one list so that nothing gets lost.\n\n" + listed,
             [("Joris Feenstra", s.at(-3, "10:05"),
               "Ask who touched the refunds. Since last Saturday they are on a new release (age-refunds 1.2.0, the line per "
               "transfer), and it started after that."),
              ("Sanne de Wit", s.at(-2, "09:30"),
               "The people who call think it is the new charge for a refused visit (HB-2618) eating their money."),
              ("Sanne de Wit", s.at(-1, "16:40"), "18 now. They are not all the same thing if you ask me, and some may be nothing. "
               "The people who called need an answer, so I would like to know for each what it was.")], links=(2617, 2618))
    s.ticket(2611, "task", "done", s.at(-20, "10:10"), "Order something on top until noon",
             "A customer who forgot something can order it until noon. It goes in the same van to the same door.",
             [("Mirela Dobre", s.at(-12, "14:00"), "Live from Monday. It is a drop of its own. The driver sees one stop: he asks "
               "for ID once and the app files it under the order on top.")])
    s.ticket(2612, "task", "done", s.at(-24, "09:30"), "Drinks from Tilburg",
             "The south hall fills its own shelves with drink. An order can then come in two vans on the same day, one from each "
             "hall.", [("Mirela Dobre", s.at(-10, "07:20"), "Open. Each van has its own driver, and each asks for ID at the door.")])
    s.ticket(2613, "task", "done", s.at(-18, "11:00"), "Alcohol free shelf and kitchen knives",
             "From Wednesday next week: beer and bubbles at 0.0 in the drink aisles, and kitchen knives among the household "
             "goods.", [("Noor Haddou", s.at(-9, "00:10"), "In the catalogue. The 0.0 has age 0, the knives 18.")])
    s.ticket(2614, "task", "done", s.at(-16, "13:20"), "A second adult can show ID",
             "After a refusal somebody else in the house can show ID. The driver runs the check again on the same order; what he "
             "answers last is what happened at the door. The app (5.0) sends it as a new message.",
             [("Mirela Dobre", s.at(-8, "07:45"), "The drivers have 5.0 from today.")])
    s.ticket(2615, "task", "open", s.at(-7, "10:10"), "Second adult at the pickup points too",
             "Same as at the door (HB-2614), for the tills of the pickup points from %s on: when somebody else shows ID after a "
             "refusal, the till sends it as a new message and that answer counts." % s.day(TILL_DAY),
             [("Mirela Dobre", s.at(-3, "11:20"), "The tills are updated on Wednesday. Nothing to change on our side as far as I know. "
               "No money moves on what a till says, so rows that are in the store already stay as they are.")],
             links=(2614,))
    s.ticket(2616, "task", "done", s.on("2026-02-12T09:00"), "Refunds miss bottles",
             "Drop of last week: the customer had no ID, and two of the bottles were not refunded.",
             [("Sander Kuipers", s.on("2026-02-13T11:00"), "The catalogue has no age for the old articles. Everything in beer, "
               "wine, spirits and tobacco is for 18 and over, so the run goes by the aisle now.")])
    s.ticket(2617, "task", "open", s.at(-6, "11:30"), "Drink and ID in the quarterly figures",
             "On %s I take the refunds, the charges, the accounts of the shops and the duty claims out of the stores, as they stand "
             "then. What is wrong then ends up in the figures that way." % s.day(5))
    s.ticket(2618, "task", "done", s.at(-10, "14:30"), "Charge 2.50 for a refused visit",
             "The van comes for nothing. Once a visit. It starts on a Monday.",
             [("Sander Kuipers", s.at(-4, "00:20"), "Set."),
              ("Mirela Dobre", s.at(-4, "08:40"), "The text in the app says that the amount goes on the debit of the Wednesday "
               "after, together with the rest of the week, so nobody sees it on the day itself.")])
    s.ticket(2619, "task", "done", s.at(-17, "09:15"), "New brewery, De Molen",
             "Two beers from a brewery in the south, 33 and 50 cl bottles. They come with their own catalogue file.",
             [("Noor Haddou", s.at(-7, "08:00"), "In the shop from today. Their file gives the contents in their own unit."),
              ("Joris Feenstra", s.at(-6, "09:05"), "Both beers are on the front page this week, so expect them in a lot of "
               "vans.")])


def releases(s):
    def out(job, repo, version, subject, by, staging, prod, *tags):
        s.deploy(job, "staging", s.at(staging, "14:00"), version, repo, subject, by)
        s.deploy(job, "prod", s.at(prod, "10:15"), version, repo, subject, by, *tags)

    out("age-lines", CO, "1.0.0", "age: what needs an ID", "Mirela Dobre", -58, -57)
    out("age-door", CO, "1.0.0", DOOR, "Mirela Dobre", -57, -55)
    out("age-refunds", SW, "1.0.0", "age refunds: money back for what stayed in the van", "Sander Kuipers", -56, -55)
    out("age-books", LS, "1.0.0", "age books: what the shops pay", "Noor Haddou", -55, -53)
    out("age-counter", CO, "1.0.0", "counter: ID at the pickup points", "Mirela Dobre", -52, -50)
    out("age-fees", SW, "1.0.0", "age fees: a charge for a refused visit", "Sander Kuipers", -48, -47)
    out("age-duty", LS, "1.0.0", DUTY, "Noor Haddou", -47, -45)
    out("age-door", CO, "1.1.0", DESK, "Mirela Dobre", -32, -31)
    out("age-counter", CO, "1.1.0", COUNTER_STAYS, "Mirela Dobre", -31, -30)
    out("age-refunds", SW, "1.1.0", AISLE, "Sander Kuipers", -28, -27)
    out("age-books", LS, "1.1.0", ONCE, "Noor Haddou", -25, -24)
    out("age-fees", SW, "1.1.0", FEE_DAY_ONCE, "Sander Kuipers", -21, -20)
    out("age-duty", LS, "1.1.0", HALF, "Noor Haddou", -18, -17)
    out("age-refunds", SW, "1.2.0", TRANSFER, "Sander Kuipers", -13, RELEASE_DAY, "release-deploy")
    s.setting("age-fees", "staging", s.at(-7, "15:00"), "charge_cents", CHARGE, "Sander Kuipers", "HB-2618")
    s.setting("age-fees", "prod", s.at(FEE_DAY, "00:15"), "charge_cents", CHARGE, "Sander Kuipers", "HB-2618")


def build(s):
    drops = make_drops(s)
    visits(s, drops)
    desk = intake(s, drops)
    for drop in drops:  # who had the answer for both drops
        drop["lost_pair"] = drop["kind"] == "addon" and drop.get("top") is drop and drop["pair"]["kept"][2] == "close" and \
            drop["true"] == "ok" and not drop["nobody"]
    lines_store(s, drops)
    store, made = refunds(s, drops)
    rows = []
    mark_faults(s, drops, made, rows)
    door_log(s, drops)
    finish_refunds(s, store, made, drops)
    books(s, drops, made)
    mark_entries(s, made)
    rows = duty(s, drops)
    fees(s, drops)
    mark_uncharged(s, drops)
    counter(s)
    background(s)
    lines = complaints(s, drops, made, rows)
    check_quiet(s, drops, rows, lines)
    tracker(s, lines)
    releases(s)
    found = [x for x in drops if x["second"] and not x.get("desk")]
    s.sheet("second", "msg,drop,result,at\n" + "".join("%s,%s,ok,%s\n" % (x["messages"][-1]["msg"], x["id"], s.stamp(x["messages"][-1]["at"]))
                                                    for x in found))
    s.fault("stop", (CO, DOOR, [_INTAKE]), (s.day(ADDON_DAY), s.day(ADDON_DAY + 1)), ("wrong-stop",))
    s.fault("second", (CO, DESK, [_INTAKE]), s.day(SECOND_DAY), ("wrong-second",))
    s.fault("aisle", (SW, AISLE, [_RUN]), (s.day(RANGE_DAY), s.day(RANGE_DAY + 1)), ("wrong-aisle",))
    s.fault("order", (LS, ONCE, [_BOOK]), (s.day(SPLIT_DAY), s.day(SPLIT_DAY + 1), s.day(SPLIT_DAY + 2)),
            ("wrong-order",))
    s.fault("unit", (LS, DUTY, [_CLAIM]), (s.day(ML_DAY), s.day(ML_DAY + 1)), ("wrong-unit",))
    s.lead("release", "the release 1.2.0 of age-refunds with the line per transfer", r"1\.2\.0|release|transfer",
           ["before-release", "release-deploy"])
    s.lead("charge", "the charge of 2.50 for a refused visit, HB-2618", r"charge|2\.50|2618|fee", ["before-fee"])
    s.neighbour(CO, COUNTER_STAYS)
    for number, (_, behind) in enumerate(lines, 1):
        s.report(number, behind)


def _ask(store, sql):
    return 'sqlite3 -list ../records/%s.db "%s"' % (store, sql)


def _by(repo, path, subject, name):
    """The two steps from a file to the commit that brought its fault: which commits touched it, and what the one did."""
    return [("git -C %s log --format='%%h %%s' -- %s" % (repo, path), r"^(?P<%s>\w+) %s" % (name, subject)),
            ("git -C %s show {%s}" % (repo, name), r"^\+    |^\+        ")]


def _drop(order):
    return "(SELECT id FROM drops WHERE order_no = '{%s}')" % order


TRAIL = [
    ("../bin/tkt show HB-2610", r"(?s)linked: (?P<figures>HB-\d+), (?P<charge>HB-\d+).*^1\. Order (?P<has>\w+).*^2\. Order (?P<free>\w+)"
     r".*^3\. Order (?P<father>\w+).*^6\. .*order (?P<vans>\w+).*^9\. .*claim (?P<claim>AD-\d+)"),
    ("../bin/tkt show {figures}", r"as they stand"),
    ("../bin/tkt show {charge}", r"Once a visit"),
    ("../bin/deploys show age-fees prod", r"charge_cents"),
    ("cat ../checkout-api/docs/age_door.md", r"## Putting a check right"),
    (_ask("checkout-api/age_door", "SELECT id, customer, day FROM drops WHERE order_no = '{has}'"),
     r"^(?P<drop>DL-\d+)\|(?P<customer>CU-\d+)\|(?P<day>[\d-]+)$"),
    (_ask("checkout-api/age_door", "SELECT result, by FROM checks WHERE drop_id = '{drop}'"), r"^refused\|close$"),
    (_ask("checkout-api/age_door", "SELECT d.id, c.result, c.by FROM drops d JOIN checks c ON c.drop_id = d.id WHERE d.customer "
          "= '{customer}' AND d.day = '{day}' AND d.id != '{drop}'"), r"^DL-\d+\|ok\|(?P<said>HM-\d+)$"),
    ("../bin/logs age-door --grep {said}", r"check taken msg=\w+-\d+ drop=(?P<asked>DL-\d+)"),
    (_ask("checkout-api/age_door", "SELECT order_no, customer FROM drops WHERE id = '{asked}'"), r"^TA\d+\|CU-\d+$"),
    ("../bin/tkt search order on top", r"(?P<addon>HB-\d+)"),
    ("../bin/tkt show {addon}", r"one stop"),
    ("cat ../checkout-api/checkout_api/age_door/intake.py", r"def take")]
TRAIL += _by("../checkout-api", "checkout_api/age_door/intake.py", "intake: note the ID", "stop") + [
    (_ask("checkout-api/age_door", "SELECT c.drop_id, c.result, c.by FROM drops d JOIN checks c ON c.drop_id = d.id WHERE "
          "d.order_no = '{father}'"), r"^(?P<second>DL-\d+)\|refused\|HM-\d+$"),
    ("../bin/logs age-door --grep 'drop={second} '", r"check not taken .* result=ok .* has=refused"),
    ("../bin/tkt search somebody else in the house", r"(?P<adult>HB-\d+)"),
    ("../bin/tkt show {adult}", r"answers last")]
TRAIL += _by("../checkout-api", "checkout_api/age_door/intake.py", "intake: what is written", "kept") + [
    ("cat ../checkout-api/docs/age_counter.md", r"."),
    ("cat ../checkout-api/checkout_api/age_counter/counter.py", r"had\["),
    (_ask("settlement-worker/age_refunds", "SELECT sku, aisle, min_age FROM items WHERE drop_id = %s" % _drop("free")),
     r"^\w+\|(beer|wine)\|0$"),
    ("cat docs/age_refunds.md", r"## Putting a refund right"),
    ("cat settlement_worker/age_refunds/run.py", r"aisle IN"),
    ("cat ../checkout-api/docs/age_lines.md", r"has no limit")]
TRAIL += _by(".", "settlement_worker/age_refunds/run.py", "age refunds: count by", "aisle") + [
    (_ask("settlement-worker/age_refunds", "SELECT id FROM refunds WHERE order_no = '{vans}' ORDER BY made_on, id"),
     r"(?s)^(?P<one>AR-\d+)\n(?P<two>AR-\d+)"),
    (_ask("ledger-service/age_books", "SELECT ref, cents FROM entries WHERE order_no = '{vans}'"), r"^AR-\d+\|-\d+$"),
    ("../bin/logs age-books --grep 'refund not booked .*order={vans} '", r"has=AE-"),
    ("cat ../ledger-service/docs/age_books.md", r"## Putting an entry right"),
    ("cat ../ledger-service/ledger_service/age_books/book.py", r"order_no = \?")]
TRAIL += _by("../ledger-service", "ledger_service/age_books/book.py", "age ledger: an order", "once") + [
    (_ask("ledger-service/age_duty", "SELECT r.sku, r.contents, r.unit, c.cents FROM claims c JOIN returned r ON r.id = "
          "c.returned WHERE c.id = '{claim}'"), r"\|ml\|"),
    ("cat ../ledger-service/docs/age_duty.md", r"1000 ml"),
    ("cat ../ledger-service/ledger_service/age_duty/claim.py", r"// 100")]
TRAIL += _by("../ledger-service", "ledger_service/age_duty/claim.py", "excise: claim it", "duty")
# Days the records of a fault give that are not its first day, as days from the hand-out, each with the reason.
# test_long.py --days holds this against the records at its seeds.
_SENT, _BOOKED = "the transfer of a Monday that took the wrong refund along", "booked the night after the first wrong record"
NOT_SINCE = {
    "aisle": {-7: _BOOKED, -4: _SENT, -2: "what the desk paid from the till for it, afterwards"},
    "order": {-4: _SENT},
    "second": {-7: "the refund of the night after the first answer that was not kept", -6: _BOOKED, -4: _SENT,
               -3: "a charge for such a visit, from the day the charge started", -2: "the debit of a Wednesday"},
    "stop": {-9: _BOOKED, -4: _SENT},
    "unit": {-4: "a later return of a bottle listed in ml"},
}
