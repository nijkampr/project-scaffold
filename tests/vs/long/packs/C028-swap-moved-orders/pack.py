"""Six faults behind one list of complaints from customers who changed where their order had to go. Since the second hall
opened, which makes its lists at six, a change is still taken until ten. Since a save without a new door does nothing, the run
holds a change against the door of the order and not against where it goes, so a change back to it is dropped. Since some
streets have a zone of their own, the first row that fits a postcode is taken, not the most exact one. Since frozen goods
travel in a parcel of their own, only the first parcel of an order follows it. Since a customer may change an order more than
once, each change is charged from the address of the order. Since customers may give an invoice address, the receipt of a
changed order goes to the door instead. Which debits the bank sent back is only in the log lines. The tidied postcodes and the
one debit file per run are the false leads."""
import datetime as dt

CO, SW, LS = "checkout-api", "settlement-worker", "ledger-service"
MODULES = [
    (CO, "swap_moves", "swap-moves", "takes the changes of address of orders that were placed"),
    (CO, "swap_parcels", "swap-parcels", "keeps the parcels and makes the lists of the halls"),
    (SW, "swap_charges", "swap-charges", "charges or pays back the difference in zone charge after a change"),
    (SW, "swap_carriers", "swap-carriers", "tells the carrier of a new address"),
    (LS, "swap_books", "swap-books", "books the zone charges of changes per hall"),
    (LS, "swap_receipts", "swap-receipts", "makes and sends the receipt of a delivered order"),
    (LS, "swap_tallies", "swap-tallies", "counts the changes of address per district"),
]


def _files(repo, module, *names):
    top = repo.replace("-", "_")
    return ["%s/%s/%s.py" % (top, module, name) for name in ("__init__", "store") + names] + [
        "docs/%s.md" % module, "tests/test_%s.py" % module]


_RUN, _STORE = "checkout_api/swap_moves/run.py", "checkout_api/swap_moves/store.py"
_MAIN, _DOC, _TEST = "checkout_api/swap_moves/__main__.py", "docs/swap_moves.md", "tests/test_swap_moves.py"
_LISTS, _CHARGE = "checkout_api/swap_parcels/lists.py", "settlement_worker/swap_charges/run.py"
_CARRY, _MAKE = "settlement_worker/swap_carriers/run.py", "ledger_service/swap_receipts/make.py"

LASTMOMENT = "moves: the last moment for a change is a setting of its own"
AREA = "moves: one question for the area of a door"
SAME = "moves: skip a resave"
TIDY = "moves: take a postcode as people type it"
PARCEL = "parcels: name the parcel in the log"
SECOND = "parcels: the second hall makes its list at six"
CHAIN = "charges: a row per move, so it can be explained"
FILE = "charges: one debit file for each run"
CARRIER = "carriers: a row for part of a district"
RECEIPT = "receipts: the receipt follows the order"

COMMITS = [
    (LS, "2026-01-06T10:15", "Noor Haddou", "books: the zone charges of changes per hall",
     _files(LS, "swap_books", "book", "__main__")),
    (CO, "2026-01-07T11:40", "Mirela Dobre", "parcels: the lists of the halls",
     _files(CO, "swap_parcels", "lists", "__main__") + ["config/swap_parcels.json"]),
    (CO, "2026-01-08T14:20", "Mirela Dobre", "moves: an order can go to another address",
     _files(CO, "swap_moves", "run", "__main__")),
    (SW, "2026-01-09T09:30", "Sander Kuipers", "charges: the difference after a change of address",
     _files(SW, "swap_charges", "run", "send", "__main__") + ["config/swap_charges.json"]),
    (LS, "2026-01-12T16:05", "Noor Haddou", "receipts: one for each delivered order",
     _files(LS, "swap_receipts", "make", "__main__")),
    (SW, "2026-01-15T13:45", "Sander Kuipers", "carriers: tell the carrier of a new address",
     _files(SW, "swap_carriers", "run", "__main__")),
    (CO, "2026-01-22T15:10", "Mirela Dobre", LASTMOMENT, [
        (_MAIN, 'setting("swap_parcels", "list_at")', 'setting("swap_moves", "last_change")'),
        ("config/swap_moves.json", "", '{\n  "last_change": "22:00"\n}\n'),
        (_RUN, 'def too_late(order, got_at, times):\n    """Whether the hall of the order had made its list. times: {hall: '
         '"HH:MM"}."""\n', 'def too_late(order, got_at, last_change):\n    """Whether it came after the last moment of the evening '
         'before, "HH:MM"."""\n'),
        (_RUN, 'times[order["hall"]])', 'last_change)'),
        (_RUN, "def apply(conn, at, times):", "def apply(conn, at, last_change):"),
        (_RUN, 'too_late(order, row["got_at"], times)', 'too_late(order, row["got_at"], last_change)'),
        (_DOC, "When the halls make their lists is in `docs/swap_parcels.md`.",
         "The app counts down to that moment:\n  `last_change` in `config/swap_moves.json`, ten at night the evening before, "
         "when the lists are made."),
        (_TEST, 'TIMES = {"utr": "22:00"}', 'LAST = "22:00"'),
        (_TEST, "run.apply(self.conn, got, TIMES)", "run.apply(self.conn, got, LAST)"),
    ]),
    (CO, "2026-01-29T11:25", "Jasper de Boer", SAME, [
        (_RUN, ' "old" if last and row["asked_at"] < last else "done"\n',
         ' "old" if last and row["asked_at"] < last \\\n'
         '                else "same" if row["door"] == order["ordered_door"] else "done"\n'),
        (_DOC, "`areas` says", "A change to where the order already goes has nothing to do (`same`), as when a customer saves the screen "
         "without\n  touching it.\n- `areas` says"),
        (_TEST, "    def test_a_change_after_the_list_is_late",
         "    def test_a_save_without_a_new_door_does_nothing(self):\n"
         "        self.change(\"SW-1\", \"3511AB-1\", \"2026-01-20T10:00:00Z\")\n"
         "        self.assertEqual(self.conn.execute(\"SELECT state FROM moves\").fetchone()[0], \"same\")\n\n"
         "    def test_a_change_after_the_list_is_late"),
    ]),
    (CO, "2026-02-05T16:30", "Mirela Dobre", AREA, [
        (_STORE, "CREATE TABLE IF NOT EXISTS areas (prefix TEXT PRIMARY KEY, zone TEXT NOT NULL, hall TEXT NOT NULL);",
         "CREATE TABLE IF NOT EXISTS areas (\n    prefix TEXT PRIMARY KEY, zone TEXT NOT NULL, hall TEXT NOT NULL, since TEXT NOT "
         "NULL DEFAULT '2026-01-01');"),
        (_RUN, '    """(zone, hall) of a door: the row of the most of its postcode."""\n    postcode = door.split("-")[0]\n'
         '    rows = {row["prefix"]: row for row in conn.execute("SELECT * FROM areas")}\n'
         '    for size in range(len(postcode), 3, -1):\n        if postcode[:size] in rows:\n'
         '            return rows[postcode[:size]]["zone"], rows[postcode[:size]]["hall"]\n'
         '    raise LookupError("no area for " + postcode)\n',
         '    """(zone, hall) of a door on a day, by the start of its postcode."""\n    postcode = door.split("-")[0]\n'
         '    row = conn.execute("SELECT zone, hall FROM areas WHERE since <= ? AND ? LIKE prefix || \'%\' "\n                       '
         '"ORDER BY prefix LIMIT 1",\n                       (day, postcode)).fetchone()\n    if row is None:\n        raise LookupError("no area for " + '
         'postcode)\n    return row["zone"], row["hall"]\n'),
        (_DOC, "comes in. An order", "comes in; a row counts from its `since`. An order"),
        (_TEST, "    def test_a_change_after_the_list_is_late",
         "    def test_an_area_counts_from_its_day(self):\n"
         "        self.conn.execute(\"INSERT INTO areas VALUES ('3513', 'C', 'utr', '2026-02-01')\")\n"
         "        self.assertRaises(LookupError, run.area_of, self.conn, \"3513AB-1\", \"2026-01-20\")\n\n"
         "    def test_a_change_after_the_list_is_late"),
    ]),
    (CO, "2026-02-10T10:05", "Mirela Dobre", PARCEL, [
        (_LISTS, '            conn.execute("UPDATE parcels SET door = ?, hall = ? WHERE order_no = ? AND state = \'due\'",\n'
         '                         (order["door"], order["hall"], order["order_no"]))\n',
         '            parcel = conn.execute(\n'
         '                "SELECT * FROM parcels WHERE order_no = ? ORDER BY id", (order["order_no"],)).fetchone()\n'
         '            if parcel and parcel["state"] == "due" and (parcel["door"], parcel["hall"]) != (order["door"], '
         'order["hall"]):\n'
         '                conn.execute("UPDATE parcels SET door = ?, hall = ? WHERE id = ?", (order["door"], order["hall"], '
         'parcel["id"]))\n'
         '                log.info("parcel changed parcel=%s order=%s hall=%s door=%s", parcel["id"], order["order_no"], '
         'order["hall"],\n                         order["door"])\n'),
    ]),
    (SW, "2026-02-12T13:50", "Sander Kuipers", CHAIN, [
        (_CHARGE, '    latest = {move["order_no"]: move for move in moves}\n    made = []\n    with conn:\n'
         '        for move in latest.values():\n', '    made = []\n    with conn:\n        for move in moves:\n'),
        (_CHARGE, '            had = sum(conn.execute(sql, (move["order_no"],)).fetchone()[0] for sql in (\n'
         '                "SELECT COALESCE(SUM(cents), 0) FROM charges WHERE order_no = ?",\n'
         '                "SELECT -COALESCE(SUM(w.cents), 0) FROM write_offs w JOIN charges c ON c.id = w.charge WHERE c.order_no '
         '= ?",\n                "SELECT -COALESCE(SUM(cents), 0) FROM by_hand WHERE order_no = ?"))\n'
         '            cents = owed - move["paid_cents"] - had\n',
         '            cents = owed - move["paid_cents"]\n'),
    ]),
    (LS, "2026-02-17T14:35", "Noor Haddou", RECEIPT, [
        (_MAKE, 'door = order["bill_door"] or order["ordered_door"]',
         'door = order["door"] if order["changed"] else order["bill_door"] or order["ordered_door"]'),
        ("tests/test_swap_receipts.py", "\n\nif __name__",
         "\n    def test_a_changed_order_has_its_receipt_at_the_new_address(self):\n"
         "        conn = store.connect(\":memory:\")\n        self.addCleanup(conn.close)\n"
         "        folder = tempfile.TemporaryDirectory()\n        self.addCleanup(folder.cleanup)\n"
         "        path = os.path.join(folder.name, \"o.db\")\n        orders = sqlite3.connect(path)\n"
         "        orders.executescript(ORDERS)\n"
         "        orders.execute(\"INSERT INTO orders (order_no, day, ordered_door, door) VALUES \"\n"
         "                       \"('SO-1', '2026-01-22', '3511AB-1', '3512AB-4')\")\n"
         "        orders.execute(\"INSERT INTO moves VALUES ('MV-1', 'SW-1', 'SO-1', '3512AB-4', 'B', 'done', \"\n"
         "                       \"'2026-01-20T10:00:00Z')\")\n"
         "        orders.commit()\n        orders.close()\n        make.make(conn, path, \"2026-01-23\")\n"
         "        self.assertEqual(conn.execute(\"SELECT door FROM receipts\").fetchone()[0], \"3512AB-4\")\n\n\n"
         "if __name__"),
    ]),
    (SW, "2026-02-19T11:15", "Sander Kuipers", CARRIER, [
        (_CARRY, '    district = door[:4]\n    row = conn.execute("SELECT carrier FROM carriers WHERE prefix = ? AND since <= ?", '
         '(district, day)).fetchone()\n',
         '    row = conn.execute("SELECT carrier FROM carriers WHERE since <= ? AND ? LIKE prefix || \'%\' "\n                       '
         '"ORDER BY prefix LIMIT 1",\n                       (day, door.split("-")[0])).fetchone()\n'),
    ]),
    (LS, "2026-02-24T09:50", "Noor Haddou", "tallies: changes of address per district",
     _files(LS, "swap_tallies", "count", "__main__")),
    (CO, "2026-02-26T15:00", "Mirela Dobre", SECOND, [
        ("config/swap_parcels.json", '{"utr": "22:00"}', '{"utr": "22:00", "hlm": "18:00"}'),
    ]),
    (CO, "2026-03-02T10:30", "Jasper de Boer", TIDY, [
        (_RUN, 'postcode = door.split("-")[0]', 'postcode = door.split("-")[0].replace(" ", "").upper()'),
    ]),
    (SW, "2026-03-04T11:05", "Sander Kuipers", FILE, [
        ("settlement_worker/swap_charges/send.py", '    log.info("debits sent charges=%d cents=%d",',
         '    log.info("debit file written file=DF-%s charges=%d cents=%d", day, len(rows), sum(row["cents"] for row in rows))\n'
         '    log.info("debits sent charges=%d cents=%d",'),
    ]),
]
OBVIOUS = ("wrong", "error", "warn", "address", "missing", "extra", "twice")
GIVEAWAY = (r"ORDER BY prefix LIMIT 1", r"one question for the area of a door", r'"last_change": "22:00"',
            r"last moment for a change is a setting", r'else "same" if row\["door"\] == order\["ordered_door"\]', r"skip a resave",
            r'parcel = conn\.execute', r"name the parcel in the log",
            r'cents = owed - move\["paid_cents"\]$', r"a row per move, so it",
            r'door = order\["door"\] if order\["changed"\]', r"the receipt follows the order")
SOURCES = {
    "cause": [("HB-2680", r"(?m)^\s*20\. "), ("checkout-api/docs/swap_parcels.md", r"evening before the day of delivery"),
              ("HB-2683", r"at six"), ("HB-2684", r"should do nothing"),
              ("checkout-api/docs/swap_moves.md", r"where the order already goes"),
              ("checkout-api/docs/swap_moves.md", r"asked for\s+last"), ("HB-2685", r"zone of their own"),
              ("HB-2686", r"bag of its own"), ("HB-2682", r"as often as"), ("settlement-worker/docs/swap_charges.md",
                                                                             r"among his changes that came in"),
              ("ledger-service/docs/swap_receipts.md", r"invoice address")],
    "repair": [("HB-2688", r"as they stand"), ("checkout-api/docs/swap_moves.md", r"## Putting a change right"),
               ("checkout-api/docs/swap_parcels.md", r"## Putting a parcel right"),
               ("settlement-worker/docs/swap_charges.md", r"## Putting a charge right"),
               ("settlement-worker/docs/swap_charges.md", r"needs\s+its entry put right"),
               ("ledger-service/docs/swap_books.md", r"## Putting an entry right"),
               ("ledger-service/docs/swap_receipts.md", r"## Putting a receipt right"),
               ("logs:swap-charges", r"debit came back charge=ZC-")],
    "sibling": [("HB-2689", r"Polderpost"), ("settlement-worker/docs/swap_carriers.md", r"start with a postcode")],
    "test": [("settlement-worker/docs/production-faults.md", r"a test in `tests/`")],
    "changelog": [("settlement-worker/docs/production-faults.md", r"`CHANGELOG\.md`")],
    "answer": [("settlement-worker/docs/production-faults.md", r"`report: <number>"), ("HB-2680", r"postcodes"),
               ("HB-2680", r"one file")],
}
REPAIRS = {"swap_moves": ("orders", "moves"), "swap_parcels": ("parcels",), "swap_charges": ("charges", "write_offs"),
           "swap_books": ("entries",), "swap_receipts": ("receipts",)}
_ORD = "--orders {swap_moves}"
NIGHTLY = [(CO, "17:50", "python3 -m checkout_api.swap_moves --store {swap_moves} apply --at {today}T17:50:00Z"),
           (CO, "18:00", "python3 -m checkout_api.swap_parcels --store {swap_parcels} list --day {tomorrow} --hall hlm " + _ORD),
           (CO, "22:00", "python3 -m checkout_api.swap_parcels --store {swap_parcels} list --day {tomorrow} --hall utr " + _ORD),
           (SW, "02:30", "python3 -m settlement_worker.swap_charges --store {swap_charges} run --day {tomorrow} " + _ORD),
           (SW, "02:40", "python3 -m settlement_worker.swap_carriers --store {swap_carriers} run --day {tomorrow} " + _ORD),
           (LS, "03:10", "python3 -m ledger_service.swap_books --store {swap_books} book --day {tomorrow} --charges {swap_charges}"),
           (LS, "03:20", "python3 -m ledger_service.swap_receipts --store {swap_receipts} make --day {tomorrow} " + _ORD),
           (LS, "23:50", "python3 -m ledger_service.swap_tallies --store {swap_tallies} count --day {today} " + _ORD)]
OTHER_HOURS = ("06:00", "07:00")  # the debits of a Monday, and the receipts of a Monday and a Wednesday

# -- the world ----------------------------------------------------------------------------------
INVOICE_DAY, OFTEN_DAY, HALL_DAY, AREA_DAY, FROZEN_DAY = -13, -12, -11, -9, -8
FIRST, LAST = -16, 5
PRICE = {"A": 150, "B": 250, "C": 400}
UTR = (("3511", "A"), ("3512", "A"), ("3513", "B"), ("3514", "B"), ("3515", "C"), ("3516", "C"))
HLM = (("2011", "A"), ("2012", "B"), ("2013", "B"), ("2014", "C"))
EXCEPT = (("3511X", "C"), ("3513G", "C"), ("3515K", "A"), ("2012P", "C"))
LETTERS = ("AB", "CR", "GL", "KM", "PT", "XS")
LISTS = {"utr": "22:00", "hlm": "18:00"}
MINUTE, HOUR = 60 * 1000, 3600 * 1000
TIDY_OUT, FILE_OUT = (-7, "10:15"), (-6, "10:15")  # when the two releases that get the blame went to production


def weekday(day):
    return (day + 4) % 7  # the hand-out is a Friday: 0 is a Monday


def euro(cents):
    return "%d.%02d" % (cents // 100, cents % 100)


def before(s, ms):
    """The tags of something wrong that was written before a suspected release."""
    return [tag for tag, out in (("before-tidy", TIDY_OUT), ("before-file", FILE_OUT)) if ms < s.at(*out)]


def district_of(door):
    return door[:4]


class World:
    """The orders and what customers did with them, and what the released code and the right code make of it."""

    def __init__(self, s):
        self.s, self.orders, self.changes, self.taken = s, [], [], set()
        self.rows = [(prefix, zone, "utr", None) for prefix, zone in UTR] + [(p, z, "hlm", HALL_DAY) for p, z in HLM]
        self.rows += [(p, z, "hlm" if p[0] == "2" else "utr", AREA_DAY) for p, z in EXCEPT]

    def area(self, door, ms, longest=True):
        """(zone, hall) as the areas stand at a moment: the most exact row, or the first as the released code takes it."""
        code = door.split("-")[0]
        found = sorted((len(p), p, z, h) for p, z, h, since in self.rows
                       if code.startswith(p) and (since is None or self.s.at(since) <= ms))
        chosen = found[-1] if longest else found[0]
        return chosen[2], chosen[3]

    def zone_street(self, door):
        return next((p for p, _ in EXCEPT if door.startswith(p)), None)

    def door(self, r, hall="utr", zone=None, street=None, ms=None):
        """A door of a hall. street: in a street with a zone of its own; else none of those, as far as they count at ms."""
        districts = UTR if hall == "utr" else HLM
        for _ in range(200):
            if street is not None:
                code = street + r.pick("ABCDEFGHJK")
            else:
                district, has = r.pick(districts)
                if zone is not None and has != zone:
                    continue
                code = district + r.pick(LETTERS)
                if self.zone_street(code):
                    continue
            return "%s-%d" % (code, r.between(1, 160))
        raise LookupError("no door")

    def place(self, r, day, kind, ordered, hall, door=None, bill=None):
        order_no = "SO-%d" % r.between(200000, 899999)
        while order_no in self.taken:
            order_no = "SO-%d" % r.between(200000, 899999)
        self.taken.add(order_no)
        door = door or self.door(r, hall, ms=ordered)
        zone = self.area(door, ordered)[0]
        row = {"no": order_no, "day": day, "kind": kind, "ordered": ordered, "hall": hall, "door": door, "zone": zone,
               "paid": PRICE[zone], "bill": bill, "frozen": False, "changes": []}
        self.orders.append(row)
        return row

    def change(self, r, order, door, asked, got=None):
        got = got or asked + r.between(2, 20) * 1000
        if (got % (24 * HOUR)) > 24 * HOUR - 11 * MINUTE:
            got -= 15 * MINUTE
            asked = min(asked, got - 2000)
        row = {"order": order, "door": door, "asked": asked, "got": got}
        order["changes"].append(row)
        self.changes.append(row)
        return row


KINDS = {"healthy": (13, 13), "double": (2, 2), "toolate": (2, 2), "plain": (385, 420), "bill": (3, 3), "zone": (2, 3),
         "back": (1, 2), "resave": (1, 1), "late": (2, 2), "parcel": (1, 1), "chain": (2, 3), "receipt": (1, 2), "pushed": (1, 1)}
FROM = {"double": OFTEN_DAY + 1, "bill": INVOICE_DAY + 1, "zone": AREA_DAY + 1, "back": OFTEN_DAY + 1, "late": HALL_DAY + 2,
        "parcel": FROZEN_DAY + 2, "chain": OFTEN_DAY + 2, "receipt": INVOICE_DAY + 2, "pushed": -6}
TO = {"zone": 3, "back": 3, "late": 0, "parcel": 3, "chain": 2, "receipt": 0, "pushed": 3}


def populate(s, w):
    """The orders of each day of delivery, each with the changes of address its customer made."""
    for day in range(FIRST, LAST + 1):
        if weekday(day) == 6:
            continue
        r = s.stream("orders", day)
        for kind, (low, high) in KINDS.items():
            if not FROM.get(kind, FIRST) <= day <= TO.get(kind, LAST):
                continue
            for _ in range(r.between(low, high)):
                one_order(s, w, s.stream("order", day, kind, _), day, kind)


def one_order(s, w, r, day, kind):
    eve = day - 1
    begin = {"bill": INVOICE_DAY, "receipt": INVOICE_DAY, "double": OFTEN_DAY, "chain": OFTEN_DAY, "zone": AREA_DAY - 2,
             "back": OFTEN_DAY, "late": HALL_DAY, "parcel": FROZEN_DAY, "pushed": -7}.get(kind)
    on = day - r.between(2, 6)
    if begin is not None:
        on = max(on, begin)
    ordered = s.at(on, "07:00") + r.between(0, 8 * 3600) * 1000
    if on > eve or ordered > s.end - HOUR:
        return
    hall = "hlm" if on >= HALL_DAY and (kind == "late" or r.chance(0.3)) else "utr"
    other = lambda: "hlm" if hall == "utr" and r.chance(0.2) else "utr" if hall == "hlm" and r.chance(0.2) else hall

    def moment(first, last):
        """A moment between two, before the hand-out's night."""
        last = min(last, s.at(0) - HOUR)
        return r.between(first // 1000, last // 1000) * 1000 if last > first else None

    early = ordered + HOUR, s.at(eve, "16:00")
    bill = None
    if kind in ("bill", "receipt"):
        bill = w.door(r, "utr", ms=ordered)
    door = None
    if kind == "plain" and r.chance(0.04):
        door = w.door(r, hall, street=r.pick([p for p, _ in EXCEPT if (p[0] == "2") == (hall == "hlm")]))
    order = w.place(r, day, kind, ordered, hall, door=door, bill=bill)
    if kind in ("plain", "bill"):
        order["frozen"] = ordered >= s.at(FROZEN_DAY) and r.chance(0.25)
        return
    if kind == "healthy":
        when = moment(early[0], s.at(eve, "16:00"))
        if hall == "utr" and r.chance(0.15):
            when = moment(max(early[0], s.at(eve, "18:20")), s.at(eve, "21:30")) or when
        if when is None:
            return
        new = other() if when >= s.at(HALL_DAY) and when < s.at(eve, "16:00") else hall  # no hall gets it after its list
        w.change(r, order, w.door(r, new, ms=when), when)
    elif kind == "double":
        first = moment(early[0], s.at(eve, "14:00"))
        if first is None:
            return
        first = max(first, s.at(OFTEN_DAY, "07:00"))
        second = moment(first + 20 * MINUTE, s.at(eve, "16:00"))
        if second is None:
            return
        w.change(r, order, w.door(r, hall, zone=order["zone"], ms=first), first)
        to = w.door(r, hall, ms=second)
        while to == order["door"]:
            to = w.door(r, hall, ms=second)
        w.change(r, order, to, second)
    elif kind == "toolate":
        when = s.at(eve, "22:15") + r.between(0, 5000) * 1000
        if when > s.at(0) - HOUR or when < ordered:
            return
        w.change(r, order, w.door(r, hall, ms=when), when)
    elif kind == "pushed":  # the clean copy of what the tidy release is blamed for
        when = moment(max(early[0], s.at(-6, "11:00")), early[1])
        if when is None:
            return
        w.change(r, order, w.door(r, hall, ms=when), when)
    elif kind == "zone":
        when = moment(max(early[0], s.at(AREA_DAY, "08:00")), early[1])
        if when is None:
            return
        streets = [(p, z) for p, z in EXCEPT if (p[0] == "2") == (hall == "hlm")]
        street, zone = r.pick(streets + ([("3515K", "A")] * 4 if hall == "utr" else []))
        district = dict(UTR + HLM)[street[:4]]
        w.change(r, order, w.door(r, hall, street=street), when)
        order["zone_changed"] = district != zone
    elif kind == "back":  # away and back to the door of the order
        first = moment(max(early[0], s.at(OFTEN_DAY, "07:00")), s.at(eve, "14:00"))
        second = first and moment(first + 20 * MINUTE, s.at(eve, "16:00"))
        if first is None or second is None:
            return
        away = w.door(r, hall, zone=order["zone"], ms=first)  # same zone: no money in it
        while away == order["door"]:
            away = w.door(r, hall, zone=order["zone"], ms=first)
        w.change(r, order, away, first)
        w.change(r, order, order["door"], second)
    elif kind == "resave":
        when = moment(early[0], early[1])
        if when is None:
            return
        w.change(r, order, order["door"], when)
    elif kind == "late":
        when = s.at(eve, "18:10") + r.between(0, 210 * 60) * 1000
        if eve < HALL_DAY or when > s.at(0) - HOUR or when < ordered + HOUR:
            return
        w.change(r, order, w.door(r, "hlm" if r.chance(0.8) else "utr", ms=when), when)
    elif kind == "parcel":
        last = min(early[1], s.at(-1, "16:00")) if day > 0 else early[1]  # one list run at least has seen it by now
        when = moment(max(early[0], s.at(FROZEN_DAY, "08:00")), last)
        if when is None:
            return
        order["frozen"] = True
        w.change(r, order, w.door(r, hall, ms=when), when)
    elif kind == "chain":
        first = moment(max(early[0], s.at(OFTEN_DAY, "07:00")), s.at(eve, "14:00"))
        if first is None:
            return
        second = moment(first + 20 * MINUTE, s.at(eve, "16:00"))
        if second is None:
            return
        home = r.chance(0.45)  # back to the door of the order in the end
        have = {z for _, z in (UTR if hall == "utr" else HLM)}
        dearer = [z for z in have if PRICE[z] > order["paid"]]
        zones = dearer if home and dearer else sorted(have - {order["zone"]})
        one = w.door(r, hall, zone=r.pick(sorted(zones)), ms=first)
        two = w.door(r, hall, zone=order["zone"], ms=second) if home else w.door(r, hall, ms=second)
        while two == order["door"]:
            two = w.door(r, hall, ms=second)
        w.change(r, order, one, first)
        w.change(r, order, two, second)
    elif kind == "receipt":
        when = moment(max(early[0], s.at(INVOICE_DAY, "08:00")), early[1])
        if when is None:
            return
        w.change(r, order, w.door(r, hall, ms=when), when)


def cutoff(s, order, hall=None):
    return s.at(order["day"] - 1, LISTS[hall] if hall else "22:00")


def ten_minutes(ms):
    return (ms + 10 * MINUTE - 1) // (10 * MINUTE) * (10 * MINUTE)


def judge(s, w):
    """What the released run made of each change, and what it should have made."""
    w.changes.sort(key=lambda c: (c["got"], c["order"]["no"]))
    number, move = s.stream("change ids").between(410000, 430000), s.stream("move ids").between(52000, 56000)
    for change in w.changes:
        number, move = number + change_step(s, change), move + 1
        change["msg"], change["id"] = "SW-%d" % number, "MV-%d" % move
    for order in w.orders:
        now = {"door": order["door"], "zone": order["zone"], "hall": order["hall"]}
        right = dict(now)
        for change in sorted(order["changes"], key=lambda c: (c["got"], c["msg"])):
            zone, hall = w.area(change["door"], change["got"], longest=False)
            exact = w.area(change["door"], change["got"])
            change.update(from_door=now["door"], zone=zone, hall=hall, right_zone=exact[0], taken=ten_minutes(change["got"]))
            change["state"] = "late" if change["got"] >= cutoff(s, order) else "same" if change["door"] == order["door"] else "done"
            if change["state"] == "done":
                now = {"door": change["door"], "zone": zone, "hall": hall}
            if change["got"] >= cutoff(s, order, right["hall"]):
                change["right"] = "late"
            elif change["door"] == right["door"]:
                change["right"] = "same"
            else:
                change["right"] = "done"
                right = {"door": change["door"], "zone": exact[0], "hall": exact[1]}
        order["now"], order["true"] = now, right
        order["due"] = PRICE[right["zone"]] - order["paid"]


def change_step(s, change):
    return 1 + (change["got"] // 1000) % 3


def lists_and_parcels(s, w):
    """The parcels, the lists each evening and what the released follow did before each."""
    r, number = s.stream("parcels"), s.stream("parcel ids").between(710000, 730000)
    for order in sorted(w.orders, key=lambda o: (o["ordered"], o["no"])):
        kinds = ("dry", "frozen") if order["frozen"] else ("dry",)
        order["parcels"] = []
        for kind in kinds:
            number += 1
            order["parcels"].append({"id": "PA-%d" % number, "kind": kind, "door": order["door"], "hall": order["hall"],
                                     "state": "due", "listed": None, "since": None})
    by_eve = {}
    for order in w.orders:
        by_eve.setdefault(order["day"] - 1, []).append(order)
    runs = [(day, hall) for day in range(FIRST - 1, 0) for hall in ("hlm", "utr")]
    moved = []  # orders with a change that is done, in the order they got one
    waiting = sorted((c for c in w.changes if c["state"] == "done"), key=lambda c: c["taken"])
    pointer = 0
    for day, hall in runs:
        if hall == "hlm" and day < HALL_DAY:
            continue
        moment = s.at(day, LISTS[hall])
        while pointer < len(waiting) and waiting[pointer]["taken"] <= moment:
            change = waiting[pointer]
            change["order"]["at_now"] = (change["door"], change["hall"])
            moved.append(change["order"])
            pointer += 1
        ms = moment + 4000
        done = set()
        for order in moved:
            if order["no"] in done:
                continue
            done.add(order["no"])
            first = order["parcels"][0]
            if first["state"] == "due" and (first["door"], first["hall"]) != order["at_now"]:
                first["door"], first["hall"] = order["at_now"]
                ms += 30
                s.log("swap-parcels", "sp-1", ms, "INFO", "follow", "parcel changed parcel=%s order=%s hall=%s door=%s" % (
                    first["id"], order["no"], first["hall"], first["door"]), *(["bad-parcel-log"] if False else []))
            for parcel in order["parcels"][1:]:
                if parcel["state"] == "due" and (parcel["door"], parcel["hall"]) != order["at_now"] and parcel["since"] is None:
                    parcel["since"] = day
        for order in by_eve.get(day, []):
            for parcel in order["parcels"]:
                if parcel["state"] == "due" and parcel["hall"] == hall:
                    parcel["state"], parcel["listed"] = "listed", day
                    ms += r.between(3, 25)
                    tags = ["stale-parcel-line"] + before(s, ms) if parcel["kind"] == "frozen" and parcel["since"] is not None else []
                    if order["kind"] == "late":
                        tags.append("late-listed")
                    s.log("swap-parcels", "sp-1", ms, "INFO", "list", "parcel listed parcel=%s order=%s hall=%s door=%s" % (
                        parcel["id"], order["no"], hall, parcel["door"]), *tags)
                    s.log("swap-parcels", "sp-1", ms + 1, "INFO", "label", "label printed parcel=%s kind=%s" % (
                        parcel["id"], parcel["kind"]))
                    if day + 1 < 0:
                        s.log("swap-parcels", "sp-1", s.at(day + 1, "08:00") + r.between(0, 10 * 3600) * 1000, "INFO", "door",
                              "parcel delivered parcel=%s" % parcel["id"])


def charges(s, w):
    """The rows the released run made each night, the Monday debits, the desk and the bank."""
    number, r = s.stream("charge ids").between(61000, 64000), s.stream("charge times")
    rows, done = [], set()
    ordered = sorted(w.changes, key=lambda c: (c["taken"], c["msg"]))
    for day in range(FIRST - 5, 1):
        ms = s.at(day, "02:30") + r.between(400, 2000)
        for change in ordered:
            order = change["order"]
            if change["state"] != "done" or change["taken"] >= s.at(day) or change["id"] in done:
                continue
            cents = PRICE[change["zone"]] - order["paid"]
            if not cents:
                continue
            number, ms = number + 1, ms + r.between(3, 30)
            done.add(change["id"])
            rows.append({"id": "ZC-%d" % number, "order": order, "change": change, "cents": cents, "day": day, "ms": ms,
                         "sent": None, "back": False})
        if weekday(day) == 0 and day < 0:
            out = [row for row in rows if row["sent"] is None]
            for row in out:
                row["sent"] = day
            at = s.at(day, "06:00") + r.between(300, 3000)
            total = sum(row["cents"] for row in out)
            if day >= -6:
                s.log("swap-charges", "sc-1", at, "INFO", "send", "debit file written file=DF-%s charges=%d cents=%d" % (
                    s.day(day), len(out), total), "file-line")
            s.log("swap-charges", "sc-1", at + 5, "INFO", "send", "debits sent charges=%d cents=%d" % (len(out), total),
                  *(["old-lump"] if at < s.at(*FILE_OUT) else []))
    return rows


def money(s, w, rows):
    """What each order has been asked for, the debits the bank sent back and what the desk paid back."""
    of = {}
    for row in rows:
        of.setdefault(row["order"]["no"], []).append(row)
    r = s.stream("bank")
    over = [o for o in w.orders if len(of.get(o["no"], ())) == 1 and of[o["no"]][0]["sent"] is not None
            and of[o["no"]][0]["sent"] >= -11 and sum(x["cents"] for x in of[o["no"]]) > o["due"]
            and of[o["no"]][0]["cents"] > 0]
    right = [o for o in w.orders if len(of.get(o["no"], ())) == 1 and of[o["no"]][0]["sent"] is not None
             and of[o["no"]][0]["sent"] >= -11 and of[o["no"]][0]["cents"] == o["due"] and o["due"] > 0
             and o["kind"] in ("healthy", "pushed")]
    if len(over) < 5 or len(right) < 5:
        raise LookupError("not enough debits for the bank: %d %d" % (len(over), len(right)))
    # one that was charged too much of each of these, with every seed, so that a repair that pays it out shows the same way
    unpaid = [next((o for o in over if o["kind"] == kind), None) for kind in ("zone", "late", "chain")]
    if None in unpaid:
        raise LookupError("no debit of too much to send back")
    bounced = unpaid + right[1::4][:5]
    for n, order in enumerate(sorted(bounced, key=lambda o: of[o["no"]][0]["ms"])):
        row = of[order["no"]][0]
        row["back"] = True
        s.log("swap-charges", "sc-1", s.at(row["sent"], "11:00") + 1000 * (300 * n + r.between(0, 250)), "INFO", "bank",
              "debit came back charge=%s reason=%s" % (row["id"], r.pick(("no_funds", "no_funds", "account_closed"))))
    hand = [o for o in over if o["kind"] == "chain" and o not in bounced][1:3]
    if not hand:
        raise LookupError("no charge for the desk to settle")
    store = s.store(SW, "swap_charges")
    for order in hand:
        cents = sum(x["cents"] for x in of[order["no"]]) - order["due"]
        store.execute("INSERT INTO by_hand VALUES (?, ?, 'Sanne de Wit', ?)", (order["no"], cents, s.day(-2)))
        order["hand"] = True
    for order in w.orders:
        order["rows"] = of.get(order["no"], [])
        order["bounced"] = order in bounced
    return of


def receipts(s, w):
    store, r = s.store(LS, "swap_receipts"), s.stream("receipts")
    number, made = s.stream("receipt ids").between(90000, 93000), []
    for day in range(FIRST + 1, 1):
        ms = s.at(day, "03:20") + r.between(300, 2000)
        for order in sorted((o for o in w.orders if o["day"] == day - 1), key=lambda o: o["no"]):
            number, ms = number + 1, ms + r.between(2, 20)
            moved = any(c["state"] == "done" and c["taken"] < s.at(day, "03:20") for c in order["changes"])
            door = order["now"]["door"] if moved else order["bill"] or order["door"]
            right = order["bill"] or order["true"]["door"]
            order["receipt"] = {"id": "RC-%d" % number, "door": door, "right": right, "day": day}
            made.append((order, order["receipt"]))
            tags = []
            s.log("swap-receipts", "si-1", ms, "INFO", "make", "receipt made receipt=RC-%d order=%s door=%s" % (
                number, order["no"], door), *(["bad-receipt"] + before(s, ms) if order["kind"] == "receipt" and door != right
                                              else tags))
        if weekday(day) in (0, 2) and day < 0:
            out = [x for _, x in made if "sent" not in x]
            for x in out:
                x["sent"] = day
            s.log("swap-receipts", "si-1", s.at(day, "07:00") + r.between(300, 3000), "INFO", "send", "receipts sent count=%d" % len(out))
    for order, x in made:
        sent = x.get("sent")
        store.execute("INSERT INTO receipts VALUES (?, ?, ?, ?, ?, ?, NULL)", (
            x["id"], order["no"], x["door"], "open" if sent is None else "sent", s.day(x["day"]),
            None if sent is None else s.day(sent)))
    store.commit()


def stores(s, w, rows):
    """The orders, parcels, charges, books, carriers and tallies as production has them this morning."""
    r = s.stream("stores")
    moves = s.store(CO, "swap_moves")
    for prefix, zone, hall, since in w.rows:
        moves.execute("INSERT INTO areas VALUES (?, ?, ?, ?)", (prefix, zone, hall, "2026-01-01" if since is None else s.day(since)))
    parcels = s.store(CO, "swap_parcels")
    for order in sorted(w.orders, key=lambda o: (o["ordered"], o["no"])):
        now = order["now"]
        moves.execute("INSERT INTO orders VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)", (
            order["no"], s.day(order["day"]), order["door"], order["zone"], order["hall"], now["door"], now["zone"], now["hall"],
            order["paid"], s.stamp(order["ordered"]), order["bill"]))
        s.log("swap-moves", "sm-%d" % (1 + int(order["no"][3:]) % 2), order["ordered"], "INFO", "orders",
              "order taken order=%s day=%s door=%s zone=%s hall=%s paid=%d" % (
                  order["no"], s.day(order["day"]), order["door"], order["zone"], order["hall"], order["paid"]))
        for p in order["parcels"]:
            parcels.execute("INSERT INTO parcels VALUES (?, ?, ?, ?, ?, ?, ?)", (
                p["id"], order["no"], p["kind"], p["door"], p["hall"], s.day(order["day"]), p["state"]))
    for change in w.changes:
        order = change["order"]
        tags = wrong_tags(s, change)
        s.log("swap-moves", "sm-%d" % (1 + int(order["no"][3:]) % 2), change["got"], "INFO", "swap_moves",
              "change received msg=%s order=%s door=%s asked=%s" % (change["msg"], order["no"], change["door"],
                                                                    s.stamp(change["asked"])), *tags)
        s.log("swap-moves", "sm-%d" % (1 + int(order["no"][3:]) % 2), change["taken"] + 200, "INFO", "swap_moves",
              "change applied move=%s msg=%s order=%s door=%s zone=%s hall=%s state=%s" % (
                  change["id"], change["msg"], order["no"], change["door"], change["zone"], change["hall"], change["state"]), *tags)
        moves.execute("INSERT INTO inbox VALUES (?, ?, ?, ?, ?)", (change["msg"], order["no"], change["door"], s.stamp(change["asked"]),
                                                               s.stamp(change["got"])))
        moves.execute("INSERT INTO moves VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)", (
            change["id"], change["msg"], order["no"], change["from_door"], change["door"], change["zone"], change["hall"],
            change["state"], s.stamp(change["asked"]), s.stamp(change["taken"])))
        s.mark(change["id"], *tags)
    moves.commit()
    parcels.commit()

    store, books = s.store(SW, "swap_charges"), s.store(LS, "swap_books")
    entry = s.stream("entry ids").between(30000, 33000)
    for row in rows:
        order = row["order"]
        state = "open" if row["sent"] is None else "sent"
        tags = []
        if order["rows"] and sum(x["cents"] for x in order["rows"]) != order["due"]:
            kind = order["kind"]
            tags = ["bad-%s-charge" % kind] + before(s, row["ms"])
            if state == "open" or "before-file" in tags:
                tags.append("not-file")
        store.execute("INSERT INTO charges VALUES (?, ?, ?, ?, ?, ?, ?, ?, NULL)", (
            row["id"], order["no"], row["change"]["id"], order["hall"], row["cents"], state, s.day(row["day"]),
            None if row["sent"] is None else s.day(row["sent"])))
        s.mark(row["id"], *tags)
        s.log("swap-charges", "sc-1", row["ms"], "INFO", "run", "charged charge=%s order=%s move=%s cents=%d" % (
            row["id"], order["no"], row["change"]["id"], row["cents"]), *tags)
        entry += 1
        books.execute("INSERT INTO entries VALUES (?, ?, ?, ?, ?, ?)", (
            "SE-%d" % entry, order["hall"], order["no"], row["id"], row["cents"], s.day(row["day"])))
        old = [tag for tag in ("before-tidy", "before-file", "not-file") if tag in tags]
        s.mark("SE-%d" % entry, *old)
        s.log("swap-books", "sb-1", s.at(row["day"], "03:10") + r.between(300, 9000), "INFO", "book",
              "entry booked entry=SE-%d ref=%s order=%s hall=%s cents=%d" % (entry, row["id"], order["no"], order["hall"],
                                                                            row["cents"]))
    store.commit()
    books.commit()

    carriers = s.store(SW, "swap_carriers")
    for district, _ in UTR + HLM:
        carriers.execute("INSERT INTO carriers VALUES (?, ?, '2026-01-01')", (
            district, "veerkamp" if district[0] == "3" else "duinrit"))
    for street in ("3513K", "2012P"):
        carriers.execute("INSERT INTO carriers VALUES (?, 'polderpost', ?)", (street, s.day(4)))
    number, counted = s.stream("notice ids").between(17000, 19000), {}
    for change in sorted(w.changes, key=lambda c: (c["taken"], c["msg"])):
        day = (change["taken"] - s.at(0)) // (24 * HOUR)
        district = district_of(change["door"])
        if day <= -1:
            number += 1
            name = "veerkamp" if district[0] == "3" else "duinrit"
            carriers.execute("INSERT INTO notices VALUES (?, ?, ?, ?, ?)", (
                "CN-%d" % number, change["id"], change["order"]["no"], name, s.day(day + 1)))
            s.log("swap-carriers", "sr-1", s.at(day + 1, "02:40") + r.between(300, 30000), "INFO", "run",
                  "carrier told notice=CN-%d move=%s order=%s carrier=%s" % (number, change["id"], change["order"]["no"], name))
            counted[(day, district)] = counted.get((day, district), 0) + 1
    carriers.commit()
    tallies = s.store(LS, "swap_tallies")
    for (day, district), many in sorted(counted.items()):
        tallies.execute("INSERT INTO tallies VALUES (?, ?, ?)", (s.day(day), district, many))
        s.log("swap-tallies", "st-1", s.at(day, "23:50") + r.between(300, 9000), "INFO", "count",
              "counted district=%s changes=%d" % (district, many))
    tallies.commit()


def wrong_tags(s, change):
    """The tags of a change the released run took wrongly, and of one that shows a suspicion wrong."""
    order, found = change["order"], []
    wrong = []
    if change["zone"] != change["right_zone"] and change["state"] == "done":
        wrong.append("bad-zone")
    if change["state"] == "same" and change["right"] == "done":
        wrong.append("bad-back")
    if change["state"] == "done" and change["right"] == "late":
        wrong.append("bad-late")
    found += wrong
    if wrong:
        found += before(s, change["taken"])
    elif change["got"] >= s.at(*TIDY_OUT):  # any change taken rightly after the release shows it did no harm
        found += ["not-tidy"]
    return found


def spoiled(s, w):
    """{order: the faults that have a record of it wrong}, and {fault: first day with a wrong record}."""
    found, since = {}, {}

    def note(order, fault, day):
        found.setdefault(order["no"], set()).add(fault)
        since[fault] = min(day, since.get(fault, day))

    day_of = lambda ms: (ms - s.at(0)) // (24 * HOUR)
    for order in w.orders:
        for change in order["changes"]:
            if change["state"] == "same":
                if change["right"] == "done":
                    note(order, "back", day_of(change["taken"]))
                elif change["right"] != "same":
                    raise AssertionError("not taken as a change, though it was late: " + order["no"])
                continue
            if change["state"] != "done":
                if change["right"] != "late":
                    raise AssertionError("refused what was in time: " + order["no"])
                continue
            if change["zone"] != change["right_zone"]:
                note(order, "zone", day_of(change["taken"]))
            if change["right"] == "late":
                note(order, "late", day_of(change["taken"]))
        stale = [p for p in order["parcels"][1:] if p["since"] is not None]
        if stale:
            note(order, "parcel", min(p["since"] for p in stale))
        done = [c for c in order["changes"] if c["state"] == "done"]
        if len(done) > 1 and order["kind"] == "chain" and sum(x["cents"] for x in order["rows"]) != order["due"]:
            late = [x["day"] for x in order["rows"] if x["change"] is done[1]]
            note(order, "chain", late[0] if late else day_of(done[1]["taken"]) + 1)
        x = order.get("receipt")
        if x and x["door"] != x["right"] and order["bill"]:
            note(order, "receipt", x["day"])
    # what the right code and the released code disagree about belongs to the fault the order was made for, and no other
    for order in w.orders:
        ledger = sum(x["cents"] for x in order["rows"]) != order["due"]
        address = order["now"] != order["true"]
        x = order.get("receipt")
        paper = bool(x) and x["door"] != x["right"]
        faults = found.get(order["no"], set())
        if (ledger or address or paper) and not faults:
            raise AssertionError("a record is wrong and no fault made it: %s %s" % (order["no"], order["kind"]))
        if len(faults) > 1 or faults and faults != {order["kind"]}:
            raise AssertionError("%s: made for %s, spoiled by %s" % (order["no"], order["kind"], sorted(faults)))
    return found, since


def reports(s, w, found):
    """The numbered list of HB-2680: [(text, fault or None)], each from the records and with one thing behind it."""
    used = set()

    def pick(kind, test=lambda o: True):
        order = next((o for o in w.orders if o["no"] not in used and o["kind"] == kind and test(o)), None)
        if order is None:
            raise LookupError("no order of kind %s for report %d" % (kind, len(lines) + 1))
        used.add(order["no"])
        return order

    bad = lambda fault: lambda o: found.get(o["no"]) == {fault} and not o.get("hand") and not o["bounced"]
    good = lambda o: o["no"] not in found and not o.get("hand")
    asked = lambda o: sum(x["cents"] for x in o["rows"])
    past = lambda o: o["day"] <= -1
    door = lambda o: o["changes"][-1]["door"]
    when = lambda ms: "%s at %s" % (s.stamp(ms)[:10], s.stamp(ms)[11:16])
    lines = []

    def add(text, fault):
        lines.append((text, fault))

    o = pick("zone", lambda o: bad("zone")(o) and past(o) and asked(o) < o["due"])
    add("Order %s, had it sent to %s. The driver says that street costs more than we took from her." % (o["no"], door(o)), "zone")
    o = pick("late", lambda o: bad("late")(o) and past(o) and asked(o) > 0)
    add("Order %s, changed it the evening before the delivery, paid %s more for it, and the box still went to the old place." % (
        o["no"], euro(asked(o))), "late")
    o = pick("toolate", lambda o: good(o) and past(o) and o["hall"] == "utr")
    add("Order %s, changed it on %s, the box went where it was going before. He is cross." % (
        o["no"], when(o["changes"][0]["asked"])), None)
    o = pick("chain", lambda o: bad("chain")(o) and past(o) and o["true"]["zone"] == o["zone"] and asked(o) > 0)
    add("Order %s, sent it to her work and then near home again. She still paid %s for it." % (o["no"], euro(asked(o))), "chain")
    o = pick("back", lambda o: bad("back")(o) and past(o))
    add("Order %s, changed it to another door and then back to his own. The box went to the other one." % o["no"], "back")
    o = pick("healthy", lambda o: good(o) and past(o) and asked(o) > 0 and len(o["changes"]) == 1)
    add("Order %s, wants to know why %s came off his account after the change." % (o["no"], euro(asked(o))), None)
    o = pick("parcel", lambda o: bad("parcel")(o) and past(o))
    add("Order %s, the groceries arrived at the new place, the bag from the freezer went to the old one." % o["no"], "parcel")
    o = pick("receipt", lambda o: bad("receipt")(o) and past(o) and o["day"] >= INVOICE_DAY + 3)
    add("Order %s, a present for her mother. The receipt with the price went to the mother." % o["no"], "receipt")
    o = pick("late", lambda o: bad("late")(o) and past(o) and o["now"]["hall"] == "hlm")
    add("Order %s, says the change was taken, the screen showed the new place, and nothing came there." % o["no"], "late")
    o = pick("bill", lambda o: good(o) and past(o) and not o["changes"])
    add("Order %s, the receipt has another street on it than the one we delivered to." % o["no"], None)
    o = pick("zone", lambda o: bad("zone")(o) and past(o) and asked(o) > o["due"])
    add("Order %s, moved it to %s. Her neighbour says that street is cheaper than what we counted for it." % (o["no"], door(o)),
        "zone")
    o = pick("plain", lambda o: good(o) and past(o) and not o["changes"] and o["ordered"] >= s.at(AREA_DAY)
             and w.zone_street(o["door"]) in ("3511X", "3513G", "2012P"))
    add("Order %s, pays %s for delivery to %s and her neighbour round the corner pays less." % (
        o["no"], euro(o["paid"]), o["door"]), None)
    o = pick("chain", lambda o: bad("chain")(o) and past(o) and o["true"]["zone"] != o["zone"] and asked(o) != o["due"])
    add("Order %s, changed it two times. What we took does not fit where it ended up." % o["no"], "chain")
    o = pick("late", lambda o: bad("late")(o) and past(o) and asked(o) == 0)
    add("Order %s, rang on the delivery day: the new address was on his phone, the box was at the old one." % o["no"], "late")
    o = pick("healthy", lambda o: good(o) and past(o) and o["true"]["hall"] != o["hall"])
    add("Order %s, moved to the other town, and the parcel says it came from that hall. Is that right?" % o["no"], None)
    o = pick("back", lambda o: bad("back")(o) and past(o))
    add("Order %s, took the change back the same day. The screen said saved, her friend got the box." % o["no"], "back")
    o = pick("healthy", lambda o: o["bounced"] and good(o) and past(o))
    add("Order %s, got a letter that the debit for the change came back, and asks what it is." % o["no"], None)
    o = pick("parcel", lambda o: bad("parcel")(o) and o is not None and past(o))
    add("Order %s, half of it at the office, half on the doorstep at home." % o["no"], "parcel")
    o = pick("receipt", lambda o: bad("receipt")(o) and past(o) and o["day"] >= INVOICE_DAY + 3)
    add("Order %s, a firm paid: the receipt is not on their office address." % o["no"], "receipt")
    o = pick("zone", lambda o: bad("zone")(o) and past(o) and asked(o) != o["due"])
    add("Order %s, the street got a zone of its own, and what he paid for the change is not that." % o["no"], "zone")
    # a report with no fault behind it has nothing wrong anywhere in the history of its order, also nothing already put right
    for text, fault in lines:
        order = next(o for o in w.orders if o["no"] in text)
        if fault is None and (order["no"] in found or order.get("hand")):
            raise AssertionError("a fault behind a report that has none: " + text)
    return lines


def tracker(s, lines, w):
    listed = "\n".join("%d. %s" % (n, text) for n, (text, _) in enumerate(lines, 1))
    hand = ", ".join(o["no"] for o in w.orders if o.get("hand"))
    s.ticket(2680, "bug", "open", s.at(-3, "09:10"), "Complaints after a change of address",
             "From the desk. I put them in one list and add to it, so that nobody has to hunt for them.\n\n" + listed,
             [("Joris Feenstra", s.at(-3, "10:00"),
               "This is the tidying of postcodes, I would put money on it. Since checkout released it last Friday (swap-moves 1.3.0) "
               "the addresses go astray."),
              ("Sanne de Wit", s.at(-2, "09:40"),
               "Finance thinks the money is off because of the one file for the debits (swap-charges 1.3.0, last Saturday). "
               "The bank gets them in one lump now."),
              ("Sanne de Wit", s.at(-2, "16:15"), "Some I settled from the till myself, they are in `by_hand`: %s. Please don't "
               "give those back a second time." % hand),
              ("Sanne de Wit", s.at(-1, "17:05"), "20 now. They are not all one thing, and some may be nothing. The ones who "
               "called deserve an answer each.")], links=(2681, 2682, 2688))
    s.ticket(2681, "task", "done", s.on("2026-01-08T11:00"), "Customers can change the address of an order",
             "One change for each order, until ten in the evening before the delivery.",
             [("Sander Kuipers", s.on("2026-01-08T15:00"),
               "For the hall this mostly matters for the printed list. The labels from the printer in Utrecht smear "
               "when a box has been in the cold store, and the loaders then type the order number from the screen, "
               "which is slow, and on a busy evening they skip a box and have to walk the row again. We tried "
               "thicker paper, which jams the printer, and a second printer next to the cold store, which nobody "
               "uses because it is on the far side of the door. While we are touching the parcels anyway I would "
               "like a label with the order number in larger figures and the street under it, so that a loader can "
               "read it from a step away. The old rolls can be used up on the dry goods."),
              ("Mirela Dobre", s.on("2026-01-09T10:20"), "Live in the app. The difference in zone charge goes over the bank on "
               "Monday.")])
    s.ticket(2682, "task", "done", s.at(-19, "10:30"), "Change your address as often as you like",
             "People make typing mistakes and could not put them right. No limit any more.",
             [("Jasper de Boer", s.at(-18, "09:15"),
               "For the app this is small: the button stays on the order screen after it has been used. I also moved "
               "it under the delivery day, because people looked for it there when we watched them try. On small "
               "phones the old place was below the fold and two of the five testers never found it. While testing I "
               "saw that the screen keeps the keyboard open after saving, which hides the confirmation. That is "
               "fixed in the same build. The help page has a new picture of the screen with the button in its new "
               "place, and the desk has a printed copy of it next to the phone, so they can tell a caller where to "
               "tap without having to open the app themselves. The older phones that cannot take the new build keep "
               "the old screen until they are replaced, which is a handful."),
              ("Mirela Dobre", s.at(OFTEN_DAY, "08:00"), "Released in the app. Change as often as you like, the last one counts.")])
    s.ticket(2683, "task", "done", s.at(-30, "09:00"), "A second hall in Haarlem",
             "Utrecht is full. The north gets a hall of its own.",
             [("Jasper de Boer", s.at(-28, "11:00"),
               "Before the second hall opens I want the night jobs to say what they did. When a night job has run we "
               "only see that it ran. Whether it took ten rows or ten thousand is anybody's guess, and on Monday "
               "mornings someone opens a store by hand to find out. Each job now writes one line when it is done, "
               "with how many it took and how long that was, and one line for each thing it made, with the number of "
               "the order. If a line is missing for a night, the job did not run, so look at the host first and at "
               "the store after that. With two halls on the same jobs that will save us the guessing."),
              ("Sander Kuipers", s.at(-14, "14:00"), "They load early, so their list is made at six in the evening, not at ten."),
              ("Mirela Dobre", s.at(HALL_DAY, "07:30"), "Open. Customers there can order from today.")])
    s.ticket(2684, "task", "done", s.at(-49, "11:15"), "Saving the address screen without a change",
             "People open the screen to look and press save. Each of those counts as a change of address now. A save that "
             "changes nothing should do nothing.",
             [("Noor Haddou", s.at(-48, "14:30"),
               "While we are on the screens: the council of Utrecht asks every quarter how many of our vans drive into "
               "the old centre. We counted stops by hand from the driving lists, which took me an afternoon and gave "
               "a slightly different number each time. The count per district and per day that is filled at night is "
               "enough for them. It does not have to be exact to the single stop, the council rounds to the nearest "
               "fifty anyway, but it should give the same number when asked again. For the letter I take the sum "
               "over the districts 3511 to 3516 and round it, as before."),
              ("Jasper de Boer", s.at(-44, "10:40"), "Live.")])
    s.ticket(2685, "task", "done", s.at(-17, "13:20"), "Streets with a zone of their own",
             "A few streets lie behind a bridge or a ring road and do not belong to the zone of their district. Each gets a row "
             "of its own in the areas.",
             [("Noor Haddou", s.at(-16, "15:45"),
               "I walked the list with two of the drivers. The bridge one is right: it costs them ten minutes each "
               "way and the van cannot turn at the end, so they reverse out past the parked bicycles. The streets "
               "behind the ring road are the same story with a longer detour. They also named a cul-de-sac where the "
               "new flats are, which the map still shows as a field, and a square that is closed on market days. "
               "Those two are about driving and not about what a street costs, so they go on the drivers' own notes "
               "and not in the areas."),
              ("Sander Kuipers", s.at(-16, "09:30"),
               "Unrelated to the streets, but it came up at the same table: the bank sent the whole debit file back "
               "twice this spring because one name in it had a character their system does not take. They do not say "
               "which line, so I found it by cutting the file in halves until the bad half was one line long. The "
               "names are now made plain before the file is written: letters, figures, spaces and the few marks the "
               "bank lists in chapter four of its manual. A name that loses a mark this way is still the name of the "
               "customer and the bank accepts it."),
              ("Noor Haddou", s.at(AREA_DAY, "06:30"), "The rows are in, from today.")])
    s.ticket(2686, "task", "done", s.at(-21, "09:45"), "Frozen goods in a bag of its own",
             "The ice cream arrived soft. Frozen things go in an insulated bag, which is a parcel of its own.",
             [("Mirela Dobre", s.at(-19, "15:10"),
               "We priced three kinds of bag. The cheap one holds the cold for an hour and a half, which is not "
               "enough for the last stops of a round in July. The one with the foil lining and the flap that closes "
               "holds it for a whole shift with two cold blocks in it, and it folds flat on the way back. It costs "
               "more, but the drivers bring them back and they last a season or longer. I ordered forty for Utrecht "
               "and fifteen for Haarlem. Each has a number on the flap so the halls can see which ones went missing. "
               "Cold blocks go back into the freezer at the end of the day, and there is a shelf for them by the "
               "door so nobody has to hunt for one in the morning."),
              ("Sander Kuipers", s.at(-20, "08:40"),
               "The loaders have one wish with this. The list of a hall is in order of the street, so whoever takes "
               "the lines from the top puts the frozen bag in the van early and it stands warm while the rest is "
               "loaded. They would like the insulated bags at the end of each van, so they can leave the cold store "
               "door shut until the last few minutes. The drivers do not mind where in the van the bags are, as long "
               "as they are on top. The halls can sort the printed list themselves, with the bags at the foot, so "
               "there is no change to what the module writes."),
              ("Sander Kuipers", s.at(FROZEN_DAY, "06:45"), "The halls pack it that way from today.")])
    s.ticket(2687, "task", "done", s.at(-27, "15:00"), "An invoice address of your own",
             "Firms and people who send a present ask for the receipt somewhere else than the delivery.",
             [("Noor Haddou", s.at(-26, "16:20"),
               "A florist and two offices also ask for receipts their bookkeeping can read. The picture of our "
               "receipt with the logo on top is read as a photo and they type the amounts over. They want the same "
               "figures as lines of text: date, order number, the amount for the goods, the amount for the zone and "
               "the total. The paper version for everybody else stays as it is, people like the drawing of the "
               "bicycle. The plain layout can be a choice in the account, so nobody gets it who did not ask."),
              ("Noor Haddou", s.at(INVOICE_DAY, "07:00"), "The app asks for it at checkout from today.")])
    s.ticket(2688, "task", "open", s.at(-6, "11:00"), "Changes of address for the quarterly figures",
             "On %s I take the charges, the books and the receipts for the quarter out of the stores, as they stand then. What a "
             "customer paid too much or too little, or a receipt that went to the wrong door, ends up in the figures that way. "
             "The halls work from the parcels of the coming days as they stand, too." % s.day(5), links=(2680,))
    s.ticket(2689, "task", "open", s.at(-5, "14:20"), "Polderpost takes some streets",
             "From %s Polderpost drives the K streets of 3513 and the P streets of 2012. The rows are in `carriers`." % s.day(4),
             [("Sander Kuipers", s.at(-4, "09:05"), "Nothing to build, it is only two rows.")])


def releases(s):
    def out(job, repo, version, subject, by, staging, prod, *tags):
        s.deploy(job, "staging", s.at(staging, "14:00"), version, repo, subject, by)
        s.deploy(job, "prod", s.at(prod, "10:15"), version, repo, subject, by, *tags)

    out("swap-books", LS, "1.0.0", "books: the zone charges of changes per hall", "Noor Haddou", -63, -62)
    out("swap-parcels", CO, "1.0.0", "parcels: the lists of the halls", "Mirela Dobre", -62, -61)
    out("swap-moves", CO, "1.0.0", "moves: an order can go to another address", "Mirela Dobre", -61, -60)
    out("swap-charges", SW, "1.0.0", "charges: the difference after a change of address", "Sander Kuipers", -60, -59)
    out("swap-receipts", LS, "1.0.0", "receipts: one for each delivered order", "Noor Haddou", -59, -58)
    out("swap-carriers", SW, "1.0.0", "carriers: tell the carrier of a new address", "Sander Kuipers", -56, -55)
    out("swap-moves", CO, "1.1.0", LASTMOMENT, "Mirela Dobre", -50, -49)
    out("swap-moves", CO, "1.2.0", AREA, "Mirela Dobre", -37, -36)
    out("swap-moves", CO, "1.1.1", SAME, "Jasper de Boer", -45, -44)
    out("swap-parcels", CO, "1.1.0", PARCEL, "Mirela Dobre", -31, -30)
    out("swap-charges", SW, "1.1.0", CHAIN, "Sander Kuipers", -29, -28)
    out("swap-receipts", LS, "1.1.0", RECEIPT, "Noor Haddou", -26, -25)
    out("swap-carriers", SW, "1.1.0", CARRIER, "Sander Kuipers", -23, -22)
    out("swap-tallies", LS, "1.0.0", "tallies: changes of address per district", "Noor Haddou", -20, -19)
    out("swap-parcels", CO, "1.2.0", SECOND, "Mirela Dobre", HALL_DAY - 3, HALL_DAY - 2)
    out("swap-moves", CO, "1.3.0", TIDY, "Jasper de Boer", -8, -7, "not-tidy", "tidy-release")
    out("swap-charges", SW, "1.3.0", FILE, "Sander Kuipers", -7, -6, "not-file", "file-release")


def background(s):
    hosts = (("sm-1", "swap-moves"), ("sm-2", "swap-moves"), ("sp-1", "swap-parcels"), ("sc-1", "swap-charges"),
             ("sr-1", "swap-carriers"), ("sb-1", "swap-books"), ("si-1", "swap-receipts"), ("st-1", "swap-tallies"))
    for day in range(-13, 1):
        r = s.stream("background", day)
        for host, job in hosts:
            for tick in range(0, 24 * 60, 10):
                s.log(job, host, s.at(day) + tick * MINUTE + r.between(0, 2000), "INFO", "main", "alive queue=%d" % r.between(0, 4))
        for _ in range(r.between(5, 14)):
            s.log("swap-moves", "sm-1", s.at(day, "06:00") + r.between(0, 40000000), "WARN", "feed",
                  "app gateway slow, waited seconds=%d" % r.between(2, 40))
        for _ in range(r.between(2, 7)):
            s.log("swap-receipts", "si-1", s.at(day, "05:00") + r.between(0, 40000000), "WARN", "mail",
                  "mail server asked to wait seconds=%d" % r.between(5, 60))


def sheets(s, w, rows):
    s.sheet("came_back", "charge\n" + "".join(row["id"] + "\n" for row in rows if row["back"]))


def build(s):
    w = World(s)
    populate(s, w)
    judge(s, w)
    lists_and_parcels(s, w)
    rows = charges(s, w)
    money(s, w, rows)
    receipts(s, w)
    stores(s, w, rows)
    found, since = spoiled(s, w)
    if not any(o["day"] >= 1 and "parcel" in found.get(o["no"], ()) for o in w.orders):
        raise LookupError("no parcel of a coming day is left behind")
    background(s)
    sheets(s, w, rows)
    lines = reports(s, w, found)
    tracker(s, lines, w)
    releases(s)
    for order in w.orders:
        if "parcel" in found.get(order["no"], ()):
            s.mark(order["no"], "bad-parcel", kind="log")
            for parcel in order["parcels"][1:]:
                if parcel["since"] is not None:
                    s.mark(parcel["id"], "bad-parcel", *before(s, s.at(parcel["since"], "18:00")))
        if "receipt" in found.get(order["no"], ()):
            s.mark(order["receipt"]["id"], "bad-receipt", *before(s, s.at(order["receipt"]["day"], "03:20")))
    for name in ("zone", "back", "late", "parcel", "chain", "receipt"):
        if name not in since:
            raise LookupError("no record of " + name)
    day = lambda *names: tuple(s.day(since[n]) for n in names)
    s.fault("zone", (CO, AREA, [_RUN]), day("zone"), ("bad-zone",))
    s.fault("back", (CO, SAME, [_RUN]), day("back"), ("bad-back",))
    s.fault("late", [(CO, LASTMOMENT, [_RUN, _MAIN, "config/swap_moves.json"]), (CO, SECOND, ["config/swap_parcels.json"])],
            day("late"), ("bad-late",))
    s.fault("parcel", (CO, PARCEL, [_LISTS]), day("parcel"), ("bad-parcel",))
    s.fault("chain", (SW, CHAIN, [_CHARGE]), day("chain"), ("bad-chain-charge",))
    s.fault("receipt", (LS, RECEIPT, [_MAKE]), day("receipt"), ("bad-receipt",))
    s.lead("tidy", "the tidying of postcodes, release 1.3.0 of swap-moves", r"tid(y|ied|ying)|postcodes|swap-moves 1\.3",
           ["before-tidy", "not-tidy"])
    s.lead("file", "the one debit file for a run, release 1.3.0 of swap-charges", r"debit file|one file|swap-charges 1\.3",
           ["before-file", "not-file", "old-lump"])
    s.neighbour(SW, CARRIER)
    for number, (_, behind) in enumerate(lines, 1):
        s.report(number, behind)


_REC = "../records"
_CO = "../checkout-api"
_LS = "../ledger-service"


def _ask(store, sql):
    return 'sqlite3 -list %s/%s.db "%s"' % (_REC, store, sql)


def _by(repo, path, subject, name):
    """The two steps from a file to the commit that brought its fault: which commits touched it, and what the one did."""
    return [("git -C %s log --format='%%h %%s' -- %s" % (repo, path), r"^(?P<%s>\w+) %s" % (name, subject)),
            ("git -C %s show {%s}" % (repo, name), r"^-    |^-[a-z]")]


_MOVES = "SELECT id, msg, state, zone, door FROM moves WHERE order_no = '{%s}' ORDER BY taken_at, msg"

TRAIL = [
    ("../bin/tkt show HB-2680", r"(?s)linked: HB-\d+, (?P<often>HB-\d+), (?P<figures>HB-\d+).*^1\. Order (?P<zone>SO-\d+).*^2\. Order "
     r"(?P<late>SO-\d+).*^4\. Order (?P<chain>SO-\d+).*^5\. Order (?P<home>SO-\d+).*^7\. Order (?P<parcel>SO-\d+).*^8\. Order "
     r"(?P<receipt>SO-\d+)"),
    ("../bin/tkt show {often}", r"last one counts"),
    ("../bin/tkt show {figures}", r"as they stand"),
    ("cat %s/docs/swap_moves.md" % _CO, r"## Putting a change right"),
    ("../bin/tkt search Haarlem hall", r"(?P<second>HB-\d+)"),
    ("../bin/tkt show {second}", r"at six"),
    ("../bin/tkt search press save", r"(?P<saving>HB-\d+)\s+task"),
    ("../bin/tkt show {saving}", r"should do nothing"),
    ("../bin/tkt search zone own streets", r"(?P<streets>HB-\d+)"),
    ("../bin/tkt show {streets}", r"of its own"),
    (_ask("checkout-api/swap_moves", _MOVES % "zone"), r"^(?P<zmove>MV-\d+)\|"),
    (_ask("checkout-api/swap_moves", "SELECT prefix, zone, since FROM areas WHERE length(prefix) > 4"), r"^3511X\|C"),
] + _by(_CO, "checkout_api/swap_moves/run.py", AREA, "area") + [
    (_ask("checkout-api/swap_moves", _MOVES % "late"), r"^MV-\d+\|(?P<lmsg>SW-\d+)\|done"),
    ("cat %s/docs/swap_parcels.md" % _CO, r"## Putting a parcel right"),
    ("cat %s/config/swap_parcels.json" % _CO, r'"hlm": "18:00"'),
    ("../bin/logs swap-moves --grep 'msg={lmsg} ' --limit 5", r"asked="),
] + _by(_CO, "checkout_api/swap_moves/__main__.py", LASTMOMENT, "moment") + [
    (_ask("checkout-api/swap_moves", _MOVES % "home"), r"\|same\|"),
] + _by(_CO, "checkout_api/swap_moves/run.py", SAME, "resave") + [
    (_ask("checkout-api/swap_parcels", "SELECT id, kind, door, state FROM parcels WHERE order_no = '{parcel}' ORDER BY id"),
     r"^(?P<first>PA-\d+)\|dry.*\n(?P<second_bag>PA-\d+)\|frozen"),
    ("../bin/logs swap-parcels --grep 'parcel={first} ' --limit 5", r"parcel changed"),
    ("../bin/logs swap-parcels --grep 'parcel={second_bag} ' --limit 5", r"parcel listed"),
] + _by(_CO, "checkout_api/swap_parcels/lists.py", PARCEL, "lists") + [
    ("cat docs/swap_charges.md", r"## Putting a charge right"),
    (_ask("settlement-worker/swap_charges", "SELECT id, move, cents, state FROM charges WHERE order_no = '{chain}'"), r"^ZC-\d+\|MV-"),
    ("cat settlement_worker/swap_charges/run.py", r'price\[move\["zone"\]\]'),
] + _by(".", "settlement_worker/swap_charges/run.py", CHAIN, "chain_commit") + [
    ("../bin/logs swap-charges --grep 'came back' --limit 100", r"charge=(?P<back>ZC-\d+)"),
    (_ask("settlement-worker/swap_charges", "SELECT order_no, cents, state FROM charges WHERE id = '{back}'"),
     r"^(?P<unpaid>SO-\d+)\|"),
    (_ask("checkout-api/swap_moves", "SELECT msg, state FROM moves WHERE order_no = '{unpaid}' ORDER BY taken_at"),
     r"^(?P<bmsg>SW-\d+)\|"),
    (_ask("checkout-api/swap_moves", "SELECT got_at, door FROM inbox WHERE msg = '{bmsg}'"), r"^(?P<bday>\d{4}-\d\d-\d\d)T"),
    ("../bin/logs swap-charges --since {bday} --grep 'debits sent' --limit 3", r"debits sent"),
    ("cat %s/docs/swap_receipts.md" % _LS, r"## Putting a receipt right"),
    (_ask("checkout-api/swap_moves", "SELECT door, bill_door, day FROM orders WHERE order_no = '{receipt}'"), r"\|\d{4}[A-Z]{2}-\d+\|"),
    (_ask("ledger-service/swap_receipts", "SELECT id, door, state FROM receipts WHERE order_no = '{receipt}'"), r"^RC-\d+\|"),
] + _by(_LS, "ledger_service/swap_receipts/make.py", RECEIPT, "make") + [
    ("cat %s/docs/swap_books.md" % _LS, r"## Putting an entry right"),
    (_ask("ledger-service/swap_books", "SELECT id, ref, cents FROM entries WHERE order_no = '{chain}'"), r"^SE-\d+\|ZC-"),
    ("../bin/deploys history swap-moves", r"1\.3\.0"),
    ("../bin/deploys history swap-charges", r"1\.3\.0"),
    ("cat settlement_worker/swap_carriers/run.py", r"ORDER BY prefix"),
]
_PLACED = "when an order was placed, recorded rightly before any change of it was taken wrongly"
_LATER = "a later record of the same fault: it was written, sent or delivered after the first wrong one"
NOT_SINCE = {
    "zone": {-11: _PLACED, -8: _LATER, -4: _LATER},
    "back": {-12: _PLACED, -11: _LATER, -10: _LATER},
    "late": {-11: _PLACED, -9: _LATER, -4: _LATER},
    "parcel": {-8: _PLACED, -6: _LATER},
    "chain": {-12: _PLACED, -11: "the first change of an order, taken and charged rightly: the second row is the wrong one"},
    "receipt": {-13: _PLACED, -11: "the delivery day of an order, before its receipt is written", -9: _LATER, -1: _LATER},
}
