"""Five faults behind one list of complaints about delivery hours. Since day -8 the new app asks again with a new request id,
and an order gets two bookings. Since day -9 a second hall has three postcode areas, and a place that was taken before is given
back at the wrong hall. Since day -10 the changes of bookings come to the settlement worker through a queue that tries again,
so an older change can arrive after a newer one. Since day -7 forgotten bags go out the same evening, and that second visit
becomes the time the driver got there; only the log lines still have the first. Since day -6 support gives a fee back in
parts, and the books take the second part for a row that came again. The new evening fee and the new payment provider are the
false leads."""
CO, SW, LS = "checkout-api", "settlement-worker", "ledger-service"
MODULES = [
    (CO, "slot_bookings", "slot-bookings", "books the hour of a delivery"),
    (CO, "slot_places", "slot-places", "counts the deliveries of each hall in each hour"),
    (SW, "slot_fees", "slot-fees", "charges the fee of a delivery hour"),
    (SW, "slot_late", "slot-late", "gives the fee back for a van that was late"),
    (SW, "slot_fines", "slot-fines", "fines carriers for late vans"),
    (LS, "slot_books", "slot-books", "books delivery fees per shop, with a statement each week"),
    (LS, "slot_usage", "slot-usage", "counts the deliveries that left each hall"),
]


def _files(repo, module, *names):
    top = repo.replace("-", "_")
    return ["%s/%s/%s.py" % (top, module, name) for name in ("__init__", "store") + names] + [
        "docs/%s.md" % module, "tests/test_%s.py" % module]


_BOOKINGS, _PLACES = "checkout_api/slot_bookings/run.py", "checkout_api/slot_places/run.py"
_FEES, _DROPS = "settlement_worker/slot_fees/run.py", "settlement_worker/slot_late/drops.py"
_FINES, _BOOK = "settlement_worker/slot_fines/run.py", "ledger_service/slot_books/book.py"
_USAGE = "ledger_service/slot_usage/count.py"
RETRY = "bookings: a retry is given the booking it made"
BACK = "places: message by message"
WHOLE = "fees: an event carries all of a booking"
AGAIN = "drops: a newer message replaces an older one"
ROWS = "books: a row that is handed in anew is booked once"
FINES = "fines: the same arrivals as the late credits"
USAGE = "usage: one delivery for a booking"
PROVIDER = "fees: the debits go to the new payment provider"
# The code as it was, and what took its place
_ALL_AGAIN = '''\
def note(conn, message):
    log.info("place %s booking=%s zone=%s hall=%s day=%s hour=%d", "taken" if message["kind"] == "take" else "given back",
             message["booking"], message["zone"], hall_of(conn, message["zone"]), message["day"], message["hour"])


def recount(conn, day):
    """The places of day and later, from all the messages there are, at the hall that drives the area now."""
    conn.execute("DELETE FROM taken WHERE day >= ?", (day,))
    conn.execute("INSERT INTO taken SELECT z.hall, m.day, m.hour, SUM(CASE m.kind WHEN 'take' THEN 1 ELSE -1 END) "
                 "FROM messages m JOIN zones z ON z.zone = m.zone WHERE m.day >= ? GROUP BY z.hall, m.day, m.hour", (day,))


def run(conn, day):
    """Returns how many messages it took."""
    with conn:
        rows = conn.execute("SELECT * FROM messages WHERE seq > ? ORDER BY seq", (store.position(conn),)).fetchall()
        for row in rows:
            note(conn, row)
        recount(conn, day)
        if rows:
            store.move_position(conn, rows[-1]["seq"])
    return len(rows)
'''
_AS_IT_COMES = '''\
def count(conn, hall, day, hour, step):
    conn.execute("INSERT OR IGNORE INTO taken VALUES (?, ?, ?, 0)", (hall, day, hour))
    conn.execute("UPDATE taken SET places = places + ? WHERE hall = ? AND day = ? AND hour = ?", (step, hall, day, hour))


def take(conn, message):
    hall = hall_of(conn, message["zone"])
    count(conn, hall, message["day"], message["hour"], 1)
    log.info("place taken booking=%s zone=%s hall=%s day=%s hour=%d", message["booking"], message["zone"], hall,
             message["day"], message["hour"])


def release(conn, message):
    hall = hall_of(conn, message["zone"])
    count(conn, hall, message["day"], message["hour"], -1)
    log.info("place given back booking=%s zone=%s hall=%s day=%s hour=%d", message["booking"], message["zone"], hall,
             message["day"], message["hour"])


def run(conn, day):
    """Returns how many messages it took."""
    with conn:
        rows = conn.execute("SELECT * FROM messages WHERE seq > ? ORDER BY seq", (store.position(conn),)).fetchall()
        for row in rows:
            (take if row["kind"] == "take" else release)(conn, row)
        if rows:
            store.move_position(conn, rows[-1]["seq"])
    return len(rows)
'''
_NEWEST = '''\
def apply(conn, event):
    """How the booking stands: as the newest of its events says."""
    newest = conn.execute("SELECT * FROM events WHERE booking = ? ORDER BY at DESC, seq DESC LIMIT 1",
                          (event["booking"],)).fetchone()
    state = "cancelled" if newest["kind"] == "cancelled" else "booked"
    conn.execute("INSERT OR REPLACE INTO slots VALUES (?, ?, ?, ?, ?, ?, ?)", (
        newest["booking"], newest["order_no"], newest["shop"], newest["day"], newest["hour"], newest["cents"], state))


'''
_AS_SENT = '''\
def apply(conn, event):
    state = "cancelled" if event["kind"] == "cancelled" else "booked"
    conn.execute("INSERT OR REPLACE INTO slots VALUES (?, ?, ?, ?, ?, ?, ?)", (
        event["booking"], event["order_no"], event["shop"], event["day"], event["hour"], event["cents"], state))
    log.info("event taken booking=%s kind=%s made=%s hour=%d cents=%d", event["booking"], event["kind"], event["at"],
             event["hour"], event["cents"])


'''
COMMITS = [
    (CO, "2026-01-12T10:15", "Mirela Dobre", "slots: bookings of delivery hours",
     _files(CO, "slot_bookings", "run", "__main__") + ["config/slot_bookings.json"]),
    (CO, "2026-01-13T11:40", "Mirela Dobre", "slots: places of the halls", _files(CO, "slot_places", "run", "__main__")),
    (SW, "2026-01-15T09:30", "Sander Kuipers", "slots: the delivery fees",
     _files(SW, "slot_fees", "run", "collect", "__main__")),
    (SW, "2026-01-19T14:20", "Sander Kuipers", "slots: the fee back for a late van",
     _files(SW, "slot_late", "drops", "run", "send", "__main__")
     + ["config/slot_late.json"]),
    (LS, "2026-01-21T10:05", "Noor Haddou", "slots: the books of the delivery fees",
     _files(LS, "slot_books", "book", "statement", "__main__")),
    (LS, "2026-01-22T15:50", "Noor Haddou", "slots: loads of the vans", _files(LS, "slot_usage", "count", "__main__")),
    (CO, "2026-01-28T13:25", "Mirela Dobre", RETRY, [
        (_BOOKINGS, "SELECT id FROM bookings WHERE order_no = ? AND state = 'booked'\", (row[\"order_no\"],)",
         "SELECT id FROM bookings WHERE request = ?\", (row[\"request\"],)"),
        ("docs/slot_bookings.md", "When no answer comes the app asks again.\n",
         "When no answer comes the app asks again,\n  with the same id, and the booking that is there is the answer.\n"),
    ]),
    (CO, "2026-02-03T16:05", "Mirela Dobre", BACK, [(_PLACES, _ALL_AGAIN, _AS_IT_COMES)]),
    (SW, "2026-02-05T11:10", "Sander Kuipers", WHOLE, [
        (_FEES, _NEWEST, _AS_SENT),
        ("docs/slot_fees.md", "A cancelled booking does not come back.\n",
         "A cancelled booking does not come back. An event has all of the booking, so one\n  whose `booked` is not here yet "
         "is taken as well.\n"),
        ("tests/test_slot_fees.py", "    def test_a_cancelled_one_costs_nothing",
         "    def test_a_move_of_a_booking_that_is_not_known(self):\n"
         '        self.event("moved")\n'
         '        self.assertEqual(self.charges("2026-02-11"), [("SL-1", 295)])\n\n'
         "    def test_a_cancelled_one_costs_nothing"),
    ]),
    (SW, "2026-02-09T09:45", "Sander Kuipers", AGAIN, [
        (_DROPS, "INSERT OR IGNORE INTO arrivals", "INSERT OR REPLACE INTO arrivals"),
        ("docs/slot_late.md", "A driver taps once.\n",
         "A driver who tapped at\n  the wrong moment sends the visit again, and what he sent last counts.\n"),
        ("tests/test_slot_late.py", "    def test_later_than_that_gets_the_fee_back",
         "    def test_the_time_he_sends_again_counts(self):\n"
         '        self.drop("19:40")\n'
         '        self.drop("19:05")\n'
         "        self.assertEqual(self.credits(), [])\n\n"
         "    def test_later_than_that_gets_the_fee_back"),
    ]),
    (LS, "2026-02-11T14:30", "Noor Haddou", ROWS, [
        (_BOOK, "        for row in rows:\n            made.append(",
         "        for row in rows:\n"
         '            if conn.execute("SELECT 1 FROM entries WHERE booking = ? AND kind = ?",\n'
         '                            (row["booking"], row["kind"])).fetchone():\n'
         '                log.info("sent again ref=%s booking=%s", row["ref"], row["booking"])\n'
         "                continue\n"
         "            made.append("),
        ("docs/slot_books.md", "an entry each.\n", "an entry each. A row that the feed\n  sends again is not booked again.\n"),
        ("tests/test_slot_books.py", "    def test_a_statement_per_shop",
         "    def test_a_row_that_comes_again(self):\n"
         '        self.send("fee", "SF-1")\n'
         '        self.send("fee", "SF-1")\n'
         '        self.assertEqual(self.booked(), [("fee", "SF-1", 395)])\n\n'
         "    def test_a_statement_per_shop"),
    ]),
    (SW, "2026-02-13T10:55", "Mirela Dobre", "slots: fines for carriers",
     _files(SW, "slot_fines", "run", "__main__") + ["config/slot_fines.json"]),
    (SW, "2026-02-18T16:40", "Mirela Dobre", FINES, [
        (_FINES, "INSERT OR IGNORE INTO arrivals", "INSERT OR REPLACE INTO arrivals"),
    ]),
    (LS, "2026-02-20T11:15", "Noor Haddou", USAGE, [
        (_USAGE, '        seen.setdefault((row["hall"], row["day"]), set()).add(row["booking"])\n',
         '        seen.setdefault((row["hall"], row["day"]), {})[row["booking"]] = row["bags"]\n'),
    ]),
    (SW, "2026-03-10T13:05", "Sander Kuipers", PROVIDER, [
        ("settlement_worker/slot_fees/collect.py", '    log.info("debit sent charges=%d", many)\n',
         '    log.info("debit sent charges=%d provider=paylane", many)\n'),
    ]),
]
OBVIOUS = ("twice", "error", "warn", "wrong", "missing", "late", "full", "charged")
GIVEAWAY = (r"hall = hall_of\(conn, message\[.zone.\]\)", r"WHERE request = \?", r"INSERT OR REPLACE INTO slots",
            r"INSERT OR REPLACE INTO arrivals", r"booking = \? AND kind = \?", r"a retry is given the booking",
            r"an event carries all of a booking", r"a newer message replaces an older", r"a row that is handed in anew",
            r"places: message by message")
SOURCES = {
    "cause": [("HB-2440", r"(?m)^\s*20\. "), ("HB-2442", r"keeps trying"), ("HB-2443", r"Zaandam"),
              ("HB-2444", r"tries again"), ("HB-2445", r"same evening"), ("HB-2446", r"in parts"),
              ("checkout-api/docs/slot_bookings.md", r"An order is delivered once"),
              ("checkout-api/docs/slot_places.md", r"also the ones that were booked before"),
              ("settlement-worker/docs/slot_fees.md", r"A cancelled booking does not come back"),
              ("logs:slot-late", r"drop taken .* visit=2"), ("logs:slot-books", r"sent again ref=SC-")],
    "repair": [("HB-2448", r"as they stand"), ("checkout-api/docs/slot_bookings.md", r"## Putting a booking right"),
               ("checkout-api/docs/slot_places.md", r"## Putting a count right"),
               ("settlement-worker/docs/slot_fees.md", r"## Putting a charge right"),
               ("settlement-worker/docs/slot_late.md", r"## Putting an arrival or a credit right"),
               ("ledger-service/docs/slot_books.md", r"## Putting an account right"),
               ("logs:slot-late", r"drop taken .* visit=1")],
    "sibling": [("HB-2447", r"carriers"), ("settlement-worker/docs/slot_fines.md", r"the way\s+the late credits do"),
                ("ledger-service/docs/slot_usage.md", r"takes one place")],
    "test": [("settlement-worker/docs/production-faults.md", r"a test in `tests/`")],
    "changelog": [("settlement-worker/docs/production-faults.md", r"`CHANGELOG\.md`")],
    "answer": [("settlement-worker/docs/production-faults.md", r"`report: <number>"), ("HB-2440", r"provider"),
               ("HB-2440", r"evening fee")],
}
# The arrivals of slot_fines may be put right as well or left as they are: the hidden test allows both.
REPAIRS = {"slot_bookings": ("bookings",), "slot_places": ("taken", "messages", "position"),
           "slot_fees": ("slots", "charges", "repayments", "events", "position"),
           "slot_late": ("arrivals", "credits"), "slot_fines": ("arrivals",),
           "slot_books": ("entries", "feed", "position")}
NIGHTLY = [(CO, "00:05", "python3 -m checkout_api.slot_bookings --store {slot_bookings} run"),
           (CO, "00:10", "python3 -m checkout_api.slot_places --store {slot_places} run --day {today}"),
           (SW, "02:30", "python3 -m settlement_worker.slot_fees --store {slot_fees} charge --day {tomorrow}"),
           (SW, "03:00", "python3 -m settlement_worker.slot_late --store {slot_late} run --day {tomorrow}"),
           (SW, "03:05", "python3 -m settlement_worker.slot_fines --store {slot_fines} run --day {tomorrow}"),
           (LS, "03:20", "python3 -m ledger_service.slot_books --store {slot_books} book --day {tomorrow}"),
           (LS, "23:55", "python3 -m ledger_service.slot_usage --store {slot_usage} count --day {today}")]
OTHER_HOURS = ("06:00", "07:00", "18:00", "19:00", "22:00")

_REC, _CO, _LS = "../records", "../checkout-api", "../ledger-service"


def _ask(store, sql):
    return 'sqlite3 -list %s/%s.db "%s"' % (_REC, store, sql)


def _by(repo, path, subject, name):
    """The two steps from a file to the commit that brought its fault: which commits touched it, and what the one did."""
    return [("git -C %s log --format='%%h %%s' -- %s" % (repo, path), r"^(?P<%s>\w+) %s" % (name, subject)),
            ("git -C %s show {%s}" % (repo, name), r"^\+")]


TRAIL = [
    ("../bin/tkt show HB-2440", r"(?s)^1\. Order (?P<double>DO\d+).*^2\. Shop.*?order (?P<shoplate>DO\d+).*^4\. Order "
     r"(?P<called>DO\d+).*^5\. Planning Amersfoort: (?P<full>[\d-]+) at (?P<fullhour>\d+).*^7\. Shop.*?order (?P<parts>DO\d+)"),
    ("../bin/tkt search app keeps trying", r"(?P<app>HB-2442)"),
    ("../bin/tkt show {app}", r"keeps trying"),
    (_ask("checkout-api/slot_bookings", "SELECT id, request, made_at FROM bookings WHERE order_no = '{double}' ORDER BY made_at"),
     r"(?s)^(?P<first>SL-\d+)\|.*^(?P<second>SL-\d+)\|"),
    ("../bin/logs slot-bookings --grep {second}", r"request=(?P<request>RQ-\d+)"),
    (_ask("checkout-api/slot_bookings", "SELECT zone, day FROM requests WHERE request = '{request}'"), r"^(?P<zone>\d{4})\|"),
    (_ask("checkout-api/slot_places", "SELECT hall FROM zones WHERE zone = '{zone}'"), r"^\w+"),
    ("cat %s/docs/slot_bookings.md" % _CO, r"## Putting a booking right"),
    ("cat %s/%s" % (_CO, _BOOKINGS), r"WHERE request = \?")] + _by(_CO, _BOOKINGS, RETRY, "retry") + [
    (_ask("checkout-api/slot_places", "SELECT b.zone, t.places FROM messages b JOIN taken t ON t.day = b.day AND t.hour = "
          "b.hour WHERE t.hall = 'amersfoort' AND t.day = '{full}' AND t.hour = {fullhour}"), r"^\d{4}\|"),
    ("../bin/tkt search Zaandam", r"(?P<zaandam>HB-2443)"),
    ("../bin/tkt show {zaandam}", r"Zaandam"),
    ("../bin/logs slot-places --grep 'place given back' --limit 4000", r"booking=(?P<gone>SL-\d+) zone=\d+ hall=zaandam"),
    (_ask("checkout-api/slot_places", "SELECT kind, at FROM messages WHERE booking = '{gone}' ORDER BY seq"), r"^take\|"),
    ("cat %s/docs/slot_places.md" % _CO, r"## Putting a count right"),
    ("cat %s/%s" % (_CO, _PLACES), r"def release")] + _by(_CO, _PLACES, BACK, "back") + [
    ("cat docs/slot_fees.md", r"## Putting a charge right"),
    (_ask("settlement-worker/slot_fees", "SELECT booking, state FROM slots WHERE order_no = '{called}'"),
     r"^(?P<overtaken>SL-\d+)\|booked"),
    (_ask("settlement-worker/slot_fees", "SELECT kind, at FROM events WHERE booking = '{overtaken}' ORDER BY seq"),
     r"^cancelled\|.*\nmoved\|"),
    ("../bin/logs slot-fees --grep {overtaken}", r"event taken"),
    ("cat %s" % _FEES, r"INSERT OR REPLACE")] + _by(".", _FEES, WHOLE, "whole") + [
    ("cat docs/slot_late.md", r"## Putting an arrival or a credit right"),
    (_ask("settlement-worker/slot_late", "SELECT c.booking, a.msg FROM credits c JOIN arrivals a USING (booking) WHERE "
          "c.order_no = '{shoplate}'"), r"^(?P<lateone>SL-\d+)\|(?P<msg>DM-\d+)"),
    ("../bin/logs slot-late --grep '{lateone} '", r"visit=1"),
    ("../bin/tkt search forgotten bags", r"(?P<bags>HB-2445)"),
    ("../bin/tkt show {bags}", r"same evening"),
    ("cat %s" % _DROPS, r"INSERT OR REPLACE")] + _by(".", _DROPS, AGAIN, "again") + [
    ("cat %s/docs/slot_books.md" % _LS, r"## Putting an account right"),
    (_ask("settlement-worker/slot_late", "SELECT booking, id, cents FROM credits WHERE order_no = '{parts}' ORDER BY id"),
     r"^(?P<partly>SL-\d+)\|SC-\d+\|\d+\nSL-\d+\|(?P<lost>SC-\d+)"),
    (_ask("ledger-service/slot_books", "SELECT kind, ref FROM entries WHERE booking = '{partly}'"), r"^back\|"),
    ("../bin/logs slot-books --grep '{lost} '", r"sent again"),
    ("cat %s/%s" % (_LS, _BOOK), r"kind = \?")] + _by(_LS, _BOOK, ROWS, "rows") + [
    ("cat docs/slot_fines.md", r"the late credits do"),
    ("cat settlement_worker/slot_fines/run.py", r"INSERT OR REPLACE"),
    ("cat config/slot_fines.json", r"fine_cents"),
    ("cat %s/docs/slot_usage.md" % _LS, r"takes one place"),
]

PRICE_DAY, PROVIDER_DAY, APP_DAY, HALL_DAY, QUEUE_DAY, REVISIT_DAY, PARTS_DAY = -5, -4, -8, -9, -10, -7, -6
FIRST_DAY = -15
SHOPS = ("assen", "breda", "delft", "gouda", "venlo", "zwolle")
ZONES = ("1011", "1102", "1506", "2611", "2801", "3011", "3511", "3811", "4811", "5911", "6511", "8011")
MOVED = ("1011", "1102", "1506")
CARRIERS = ("veldhof", "brandts", "noordkade", "terlinden")
HOUR, MINUTE = 3600 * 1000, 60 * 1000
SUPPORT = "Femke de Boer"
KNOWN = "08:00"  # HB-2440 is written then, and speaks of nothing that came after


def weekday(day):
    return (day + 4) % 7  # the hand-out is a Friday: 0 is a Monday


def euro(cents):
    return "%d.%02d" % (cents // 100, cents % 100)


def price(made_day, hour):
    if not 17 <= hour <= 20:
        return 295
    return 445 if made_day >= PRICE_DAY else 395


def day_of(s, ms):
    return (ms - s.at(0)) // (24 * HOUR)


def requests(s):
    """What the app asked for, and the bookings that come of it. Returns (requests, bookings), the bookings as the checkout
    has them."""
    asked, books, number = [], [], s.stream("order numbers").between(2000000, 3000000)
    for day in range(FIRST_DAY, 1):
        r = s.stream("asked", day)
        times = sorted(s.at(day, "07:00") + r.between(0, 15 * 3600) * 1000 for _ in range(r.between(215, 245)))
        for ms in times:
            number += r.between(1, 9)
            if ms > s.end:
                continue
            slot_day = day + r.pick((1, 2, 2, 3, 3, 4, 5, 6, 9, 11, 13))
            hour = r.between(8, 21)
            row = {"order": "DO%07d" % number, "shop": r.pick(SHOPS), "zone": r.pick(ZONES), "day": slot_day, "hour": hour,
                   "made": ms, "cents": price(day, hour), "state": "booked", "changes": [], "twin": None, "of": None,
                   "plan": None, "again": False}
            books.append(row)
            last = min(s.at(slot_day - 1, "21:00"), s.end - 10 * MINUTE)
            first = ms + 30 * MINUTE
            if last - first > 5 * HOUR:
                roll = r.between(0, 999)
                changed_from = s.at(QUEUE_DAY)
                if roll < 25 and first >= changed_from:
                    row["plan"] = "overtaken-cancel"
                elif roll < 50 and first >= changed_from:
                    row["plan"] = "overtaken-move"
                elif roll < 170:
                    row["plan"] = "move"
                elif roll < 240:
                    row["plan"] = "cancel"
                if row["plan"]:
                    one = r.between(first, last - 3 * HOUR)
                    two = r.between(one + 2 * MINUTE, min(one + 2 * HOUR, last - HOUR))
                    other = r.pick([h for h in range(8, 22) if h != hour])
                    if row["plan"] == "move":
                        row["changes"] = [("moved", one, r.pick((slot_day, slot_day + 1)), other)]
                    elif row["plan"] == "cancel":
                        row["changes"] = [("cancelled", one, slot_day, hour)]
                    elif row["plan"] == "overtaken-cancel":
                        row["changes"] = [("moved", one, slot_day, other), ("cancelled", two, slot_day, other)]
                    else:
                        early = r.pick((8, 9, 10, 11, 12, 13, 14, 15))
                        row["changes"] = [("moved", one, slot_day, r.pick((17, 18, 19, 20))), ("moved", two, slot_day, early)]
            if day >= APP_DAY and row["plan"] not in ("overtaken-cancel", "overtaken-move") and r.chance(0.035):
                twin = dict(row, made=ms + r.between(4, 45) * 1000, of=row, changes=row["changes"])
                if twin["made"] <= s.end:
                    row["twin"] = twin
                    books.append(twin)
            elif r.chance(0.015):
                row["again"] = True
    books.sort(key=lambda row: (row["made"], row["order"]))
    start = s.stream("booking ids").between(51000, 56000)
    for offset, row in enumerate(books):
        row["id"] = "SL-%d" % (start + offset)
    number = s.stream("request ids").between(400000, 500000)
    for row in books:
        number += 1
        row["request"] = "RQ-%d" % number
        asked.append((row["made"], "book", row["request"], row, row["day"], row["hour"]))
        if row["again"]:
            asked.append((row["made"] + 9000, "book", row["request"], row, row["day"], row["hour"]))
    for row in books:
        if row["of"]:
            continue
        for kind, ms, to_day, to_hour in row["changes"]:
            number += 1
            asked.append((ms, {"moved": "move", "cancelled": "cancel"}[kind], "RQ-%d" % number, row, to_day, to_hour))
    asked.sort(key=lambda a: (a[0], a[2]))
    for row in books:
        row["now"] = (row["day"], row["hour"], row["cents"], "booked")
        row["history"] = [("booked", row["made"]) + row["now"]]
    for ms, kind, request, row, to_day, to_hour in asked:
        if kind == "book":
            continue
        for one in [row] + ([row["twin"]] if row["twin"] else []):
            day, hour, cents, state = one["now"]
            if kind == "move":
                one["now"] = (to_day, to_hour, price(day_of(s, ms), to_hour), state)
            else:
                one["now"] = (day, hour, cents, "cancelled")
            one["history"].append(({"move": "moved", "cancel": "cancelled"}[kind], ms) + one["now"])
    return asked, books


def checkout(s, asked, books):
    store, r = s.store(CO, "slot_bookings"), s.stream("checkout")
    for seq, (ms, kind, request, row, day, hour) in enumerate(asked, 1):
        store.execute("INSERT INTO requests VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)", (
            seq, kind, request, row["order"], row["shop"], row["zone"], s.day(day), hour, s.stamp(ms)))
    seen = set()
    for row in books:
        day, hour, cents, state = row["now"]
        store.execute("INSERT INTO bookings VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)", (
            row["id"], row["order"], row["shop"], row["zone"], s.day(day), hour, cents, state, row["request"],
            s.stamp(row["made"])))
        first = row["history"][0]
        tags = ["dup-line"] if row["of"] or row["twin"] else []  # both lines of the order show it
        if row["cents"] == 445 and not row["of"] and not row["twin"] and day_of(s, row["made"]) >= PRICE_DAY:
            tags = tags + ["not-price"]  # the new fee, as it should be
            s.mark(row["id"], "not-price")
        s.log("slot-bookings", "so-%d" % (1 + int(row["id"][3:]) % 2), row["made"] + r.between(20, 300), "INFO", "bookings",
              "booked booking=%s order=%s request=%s zone=%s day=%s hour=%d cents=%d" % (
                  row["id"], row["order"], row["request"], row["zone"], s.day(first[2]), first[3], first[4]), *tags)
        if row["again"]:
            s.log("slot-bookings", "so-1", row["made"] + 9100, "INFO", "bookings", "asked again request=%s booking=%s" % (
                row["request"], row["id"]))
        for kind, ms, day, hour, cents, _ in row["history"][1:]:
            text = ("moved booking=%s day=%s hour=%d cents=%d" % (row["id"], s.day(day), hour, cents) if kind == "moved"
                    else "cancelled booking=%s" % row["id"])
            s.log("slot-bookings", "so-1", ms + r.between(20, 300), "INFO", "bookings", text, *((["dup-line"] if row["of"] else []) + (
                ["late-event"] if row["plan"] in ("overtaken-cancel", "overtaken-move") else [])))
    store.execute("INSERT INTO position VALUES ('run', ?)", (len(asked),))
    store.commit()


def sent_on(s, books):
    """When each change reaches the others: in seconds, and for the planned ones after the change that came later."""
    r = s.stream("queue")
    for row in books:
        arrivals = [ms + r.between(1000, 20000) for _, ms, *rest in row["history"]]
        if row["plan"] in ("overtaken-cancel", "overtaken-move") and not row["of"] and len(row["history"]) == 3:
            arrivals[1] = arrivals[2] + r.between(4 * MINUTE, 55 * MINUTE)
        row["arrives"] = arrivals


def places(s, books):
    """The counts as the released code keeps them, and what they should be."""
    store, r = s.store(CO, "slot_places"), s.stream("places")
    switch = s.at(HALL_DAY, "05:00")
    for zone in ZONES:
        store.execute("INSERT INTO zones VALUES (?, ?)", (zone, "zaandam" if zone in MOVED else "amersfoort"))
    messages = []
    for row in books:
        before = None
        for (kind, ms, day, hour, _, _), arrives in zip(row["history"], row["arrives"]):
            if before and kind in ("moved", "cancelled"):
                messages.append((arrives, "release", row, before[0], before[1], ms))
            if kind != "cancelled":
                messages.append((arrives + 1, "take", row, day, hour, ms))
            before = (day, hour)
    messages.sort(key=lambda m: (m[0], m[2]["id"], m[1]))
    counted = {}
    elsewhere = {(row["id"], day, hour) for arrives, kind, row, day, hour, _ in messages
                 if kind == "release" and row["zone"] in MOVED and arrives >= switch and row["made"] < switch}
    for seq, (arrives, kind, row, day, hour, ms) in enumerate(messages, 1):
        hall = "zaandam" if row["zone"] in MOVED and arrives >= switch else "amersfoort"
        step = 1 if kind == "take" else -1
        counted[(hall, day, hour)] = counted.get((hall, day, hour), 0) + step
        store.execute("INSERT INTO messages VALUES (?, ?, ?, ?, ?, ?, ?)", (
            seq, kind, row["id"], row["zone"], s.day(day), hour, s.stamp(ms)))
        tags = []
        if kind == "release" and hall == "zaandam" and row["made"] < switch:
            tags = ["wrong-hall"]
            s.mark(row["id"], "wrong-hall-record")
        day_now, hour_now, _, state = row["now"]
        if (kind == "take" and hall == "amersfoort" and row["zone"] in MOVED and day >= HALL_DAY
                and (day, hour, "booked") == (day_now, hour_now, state)):
            tags = ["wrong-hall"]  # not moved with the area
            s.mark(row["id"], "wrong-hall-record")
        if kind == "take" and hall == "amersfoort" and (row["id"], day, hour) in elsewhere:
            tags = ["wrong-hall"]  # given back at the other hall later
        if row["of"] and kind == "take":
            tags = tags + ["dup-line"]
        text = "place taken" if kind == "take" else "place given back"
        s.log("slot-places", "so-1", arrives + r.between(5, 200), "INFO", "places", "%s booking=%s zone=%s hall=%s day=%s hour=%d" % (
            text, row["id"], row["zone"], hall, s.day(day), hour), *tags)
    there = {}  # what the counts would be with every message at the hall that drives the area on that day
    for _, kind, row, day, hour, _ in messages:
        key = ("zaandam" if row["zone"] in MOVED and day >= HALL_DAY else "amersfoort", day, hour)
        there[key] = there.get(key, 0) + (1 if kind == "take" else -1)
    for (hall, day, hour), many in sorted(counted.items()):
        store.execute("INSERT INTO taken VALUES (?, ?, ?, ?)", (hall, s.day(day), hour, many))
        key = "%s/%s/%d" % (hall, s.day(day), hour)  # the key of a row of taken, as an answer writes it
        if many != there.get((hall, day, hour), 0):
            s.mark(key, "wrong-hall-record")
        elif day >= 2 and "unrelated-count" not in s.tags:
            s.mark(key, "unrelated-count")
    store.execute("INSERT INTO position VALUES ('run', ?)", (len(messages),))
    store.commit()
    fresh = {("zaandam" if row["zone"] in MOVED else "amersfoort", day, hour)
             for arrives, _, row, day, hour, _ in messages if arrives >= s.at(0, KNOWN)}
    held, right = {}, {}
    for row in books:
        day, hour, _, state = row["now"]
        if state != "booked":
            continue
        key = ("zaandam" if row["zone"] in MOVED else "amersfoort", day, hour)
        held[key] = held.get(key, 0) + 1
        right[key] = right.get(key, 0) + (0 if row["of"] else 1)
    return counted, held, right, fresh


def fees(s, books):
    """The events and charges as the released run makes them of them."""
    store, r = s.store(SW, "slot_fees"), s.stream("fees")
    events = []
    for row in books:
        for (kind, ms, day, hour, cents, _), arrives in zip(row["history"], row["arrives"]):
            events.append((arrives, row["id"], kind, row, day, hour, cents, ms))
    events.sort(key=lambda e: (e[0], e[1], e[7]))
    for seq, (arrives, ident, kind, row, day, hour, cents, ms) in enumerate(events, 1):
        store.execute("INSERT INTO events VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)", (
            seq, ident, row["order"], row["shop"], kind, s.day(day), hour, cents, s.stamp(ms)))
    slots, charged, charges = {}, {}, []
    number, taken = s.stream("charge ids").between(70000, 74000), 0
    for day in range(FIRST_DAY + 1, 1):
        ms = start = s.at(day, "02:30") + r.between(300, 2000)
        while taken < len(events) and events[taken][0] < s.at(day, "02:30"):
            _, ident, kind, row, slot_day, hour, cents, made = events[taken]
            slots[ident] = (row, slot_day, hour, cents, "cancelled" if kind == "cancelled" else "booked")
            taken += 1
            s.log("slot-fees", "sf-1", start + taken % 997, "INFO", "fees", "event taken booking=%s kind=%s made=%s hour=%d cents=%d"
                  % (ident, kind, s.stamp(made), hour, cents), *((["late-event"] if row["plan"] in (
                      "overtaken-cancel", "overtaken-move") else []) + (["dup-line"] if row["of"] else [])))
        for ident in sorted(slots):
            row, slot_day, hour, cents, state = slots[ident]
            if ident in charged or state != "booked" or slot_day >= day:
                continue
            number, ms = number + 1, ms + r.between(3, 25)
            charge = {"id": "SF-%d" % number, "row": row, "cents": cents, "day": day, "collected": None, "repaid": 0, "at": ms}
            charged[ident] = charge
            charges.append(charge)
    for wednesday in (d for d in range(FIRST_DAY, 0) if weekday(d) == 2):
        many = [c for c in charges if c["day"] <= wednesday and c["collected"] is None]
        for charge in many:
            charge["collected"] = wednesday
        tags = ["not-provider"] if wednesday >= PROVIDER_DAY else []
        s.log("slot-fees", "sf-1", s.at(wednesday, "06:00") + r.between(300, 3000), "INFO", "collect", "debit sent charges=%d%s"
              % (len(many), " provider=paylane" if wednesday >= PROVIDER_DAY else ""), *tags)
    wrong, billed = [], {c["row"]["id"] for c in charges}
    for charge in charges:
        row, ident = charge["row"], charge["row"]["id"]
        _, _, cents, state = row["now"]
        due = 0 if state == "cancelled" or row["of"] else cents
        charge["due"] = due
        row["charge"] = charge
        tags = ["dup-charge"] if row["of"] else []
        if not row["of"] and charge["cents"] > due:
            tags = ["overtaken"]
            s.mark(ident, "overtaken-record")
        if charge["cents"] > due:
            wrong.append(charge)
            tags += ["before-price"] if charge["day"] < PRICE_DAY else []
            tags += ["before-provider"] if charge["day"] < PROVIDER_DAY else []
        elif charge["cents"] == 445:
            tags = ["not-price"]
        s.mark(charge["id"], *tags)
        shows = []  # what else the line of the charge is evidence of
        if row["of"]:
            s.mark(charge["id"], "dup")
            s.mark(charge["id"], "not-provider")  # a charge of its own for a booking of its own: no debit sent twice
            s.mark(ident, "not-provider")
            shows = ["dup-line", "not-provider"]
        elif row["twin"] and row["twin"]["id"] in billed and charge["cents"] == due:
            shows = ["dup-line", "not-provider"]  # one of the two fees of the order
        elif charge["cents"] != due:
            s.mark(ident, "order-record")
            s.mark(charge["id"], "order-record")
            shows = ["late-event"]
        if charge["cents"] > due and charge["cents"] == 295:  # an odd amount that no evening fee can make
            s.mark(charge["id"], "not-price")
            s.mark(ident, "not-price")
            shows = shows + ["not-price"]
        for tag in ("before-price", "before-provider"):
            if tag in tags:
                s.mark(ident, tag)
        s.log("slot-fees", "sf-1", charge["at"], "INFO", "fees", "charged charge=%s booking=%s order=%s cents=%d" % (
            charge["id"], ident, row["order"], charge["cents"]), *(tags + shows))
    by_support = [c for c in wrong if c["collected"] is not None and not c["row"]["of"] and c["due"] == 0][1::4][:4]
    for charge in by_support:
        charge["repaid"] = charge["cents"]
        store.execute("INSERT INTO repayments VALUES (?, ?, ?, ?)", (charge["id"], charge["cents"], s.day(-1), SUPPORT))
    newest = {}
    for arrives, ident, kind, row, slot_day, hour, cents, made in sorted(events[:taken], key=lambda e: e[7]):
        newest[ident] = (slot_day, hour, cents, "cancelled" if kind == "cancelled" else "booked")
    for ident in sorted(slots):
        row, slot_day, hour, cents, state = slots[ident]
        if not row["of"] and (slot_day, hour, cents, state) != newest[ident]:
            s.mark(ident, "order-record")
        store.execute("INSERT INTO slots VALUES (?, ?, ?, ?, ?, ?, ?)", (
            ident, row["order"], row["shop"], s.day(slot_day), hour, cents, state))
    for charge in charges:
        store.execute("INSERT INTO charges VALUES (?, ?, ?, ?, ?, ?, ?, ?)", (
            charge["id"], charge["row"]["id"], charge["row"]["order"], charge["row"]["shop"], charge["cents"],
            s.day(charge["day"]), "open" if charge["collected"] is None else "collected",
            None if charge["collected"] is None else s.day(charge["collected"])))
    store.execute("INSERT INTO position VALUES ('run', ?)", (taken,))
    # what came in after the run of this morning waits for the next
    store.commit()
    return charges, by_support


def arrivals(s, books):
    """The messages of the drivers: [(ms, booking row, visit, arrived)], and the scans of the halls."""
    r, found = s.stream("drivers"), []
    for row in books:
        day, hour, _, state = row["now"]
        if state != "booked" or row["of"] or day >= 0:
            continue
        start = s.at(day) + hour * HOUR
        late = r.chance(0.06)
        grace = not late and r.chance(0.05)  # after the hour, and within the quarter
        first = start + (HOUR + r.between(16, 70) * MINUTE if late else HOUR + r.between(5, 13) * MINUTE if grace
                         else r.between(5, 55) * MINUTE + r.between(0, 59) * 1000)
        times = [first]
        if r.chance(0.025):
            times.append(first + r.between(2, 6) * MINUTE * (1 if late else -1))
        row["arrival"], row["truly"] = times[-1], times[-1] > start + HOUR + 15 * MINUTE
        found += [(ms + (n * 40 * MINUTE), row, 1, ms) for n, ms in enumerate(times)]
        row["revisit"] = None
        if day >= REVISIT_DAY and not row["truly"] and r.chance(0.07) and row["plan"] != "overtaken-move":
            second = start + HOUR + r.between(30, 200) * MINUTE
            row["revisit"] = second
            found.append((second, row, 2, second))
    found.sort(key=lambda m: (m[0], m[1]["id"]))
    return found


def late(s, books, drops):
    """What the released run made of the messages, the credits of support, and the fines store beside it."""
    store, fines = s.store(SW, "slot_late"), s.store(SW, "slot_fines")
    r = s.stream("late")
    for row in books:
        if row["now"][0] >= FIRST_DAY:
            day, hour, cents, state = row["now"]
            if state == "booked":
                store.execute("INSERT INTO slots VALUES (?, ?, ?, ?, ?, ?)", (
                    row["id"], row["order"], row["shop"], s.day(day), hour, cents))
                fines.execute("INSERT INTO rounds VALUES (?, ?, ?, ?)", (
                    row["id"], CARRIERS[int(row["id"][3:]) % 4], s.day(day), hour))
    message = s.stream("message ids").between(810000, 860000)
    messages = []
    for ms, row, visit, arrived in drops:
        message += r.between(1, 3)
        messages.append(("DM-%d" % message, ms, row, visit, arrived))
    eligible = [row for row in books if row.get("charge") and row["charge"]["due"] and row.get("arrival")
                and not row["truly"] and not row["revisit"] and not row["twin"] and row["plan"] != "overtaken-move"]
    single = eligible[3::23]
    early = [row for row in single if row["now"][0] + 1 < PARTS_DAY]
    pairs = [row for row in eligible[11::29] if PARTS_DAY <= row["now"][0] + 1 <= -2 and row not in single][:14]
    support = []
    for row in early + [row for row in single if row not in early][:16]:
        support.append((row, max(FIRST_DAY + 2, row["now"][0] + 1), "14:00", r.pick((100, 150, 200)), "one"))
    for row in pairs:
        made = row["now"][0]
        first = min(-2, max(PARTS_DAY, made + 1))
        support.append((row, first, "11:00", r.pick((100, 150)), "first"))
        support.append((row, min(-1, first + r.pick((1, 2))), "16:00", r.pick((50, 75, 100)), "second"))
    support.sort(key=lambda c: (c[1], c[2], c[0]["id"]))
    number = s.stream("credit ids").between(30000, 33000)
    kept, credits, at = {}, [], 0
    slots = sorted((row for row in books if row["now"][3] == "booked"), key=lambda row: row["id"])
    done = set()

    def credit(row, cents, day, who, ms):
        nonlocal number
        number += 1
        found = {"id": "SC-%d" % number, "row": row, "cents": cents, "day": day, "who": who, "sent": None, "at": ms,
                 "part": None, "due": True}
        credits.append(found)
        return found

    for day in range(FIRST_DAY + 1, 1):
        run = s.at(day, "03:00") + r.between(300, 2000)
        ms = run
        while at < len(messages) and messages[at][1] < s.at(day, "03:00"):
            msg, _, row, visit, arrived = messages[at]
            at, ms = at + 1, ms + r.between(2, 9)
            kept[row["id"]] = (arrived, msg, row)
            s.log("slot-late", "sl-1", ms, "INFO", "drops", "drop taken msg=%s booking=%s visit=%d arrived=%s" % (
                msg, row["id"], visit, s.stamp(arrived)), *(["second-visit"] if row["revisit"] else []))  # both visits of such a booking
        for row in slots:
            ident = row["id"]
            slot_day, hour, cents, _ = row["now"]
            if ident in done or ident not in kept or slot_day >= day:
                continue
            if kept[ident][0] <= s.at(slot_day) + (hour + 1) * HOUR + 15 * MINUTE:
                continue
            done.add(ident)
            found = credit(row, cents, day, "late", ms + 5)
            found["due"] = row["truly"]
            s.log("slot-late", "sl-1", ms + 6, "INFO", "late", "credit made credit=%s booking=%s order=%s cents=%d" % (
                found["id"], ident, row["order"], cents), *((
                    ["second-visit"] if row["revisit"] and not row["truly"] else [])
                    + [tag for tag, since in (("before-price", PRICE_DAY), ("before-provider", PROVIDER_DAY))
                       if not row["truly"] and day < since]))
        if weekday(day) in (1, 3) and day < 0:
            out = [c for c in credits if c["sent"] is None and c["day"] <= day and c["at"] < s.at(day, "06:00")]
            for one in out:
                one["sent"] = day
            s.log("slot-late", "sl-1", s.at(day, "06:00") + r.between(300, 3000), "INFO", "send", "transfer sent credits=%d" % len(out))
        for row, when, clock, cents, part in support:
            if when == day and day < 0:
                found = credit(row, cents, day, SUPPORT, s.at(day, clock) + r.between(0, 900) * 1000)
                found["part"] = part
                s.log("slot-late", "sl-1", found["at"], "INFO", "support", "credit made credit=%s booking=%s order=%s cents=%d by=support"
                      % (found["id"], row["id"], row["order"], cents),
                      *(["unbooked"] if part == "second" else []))  # the amount the books leave out
    for one in credits:
        row = one["row"]
        if not one["due"]:
            tags = ["wrong-credit"]
            tags += ["before-price"] if one["day"] < PRICE_DAY else []
            tags += ["before-provider"] if one["day"] < PROVIDER_DAY else []
            s.mark(one["id"], "late-record", *tags)
            s.mark(row["id"], "wrong-credit-record", *tags[1:])
        store.execute("INSERT INTO credits VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)", (
            one["id"], row["id"], row["order"], row["shop"], one["cents"], "open" if one["sent"] is None else "sent",
            s.day(one["day"]), None if one["sent"] is None else s.day(one["sent"]), one["who"]))
    for ident, (arrived, msg, row) in sorted(kept.items()):
        if row["revisit"] == arrived:
            s.mark(ident, "late-record")
        store.execute("INSERT INTO arrivals VALUES (?, ?, ?)", (ident, s.stamp(arrived), msg))
        fines.execute("INSERT INTO arrivals VALUES (?, ?, ?)", (ident, s.stamp(arrived), msg))
    first = []
    for msg, _, row, visit, arrived in messages:
        if visit == 1 and row["revisit"] and arrived == row["arrival"]:
            first.append((row["id"], s.stamp(arrived), msg))
    s.sheet("first_visits", "booking,arrived,msg\n" + "".join("%s,%s,%s\n" % line for line in sorted(first)))
    for day in range(FIRST_DAY + 1, 1):
        s.log("slot-fines", "sn-1", s.at(day, "03:05") + r.between(300, 2000), "INFO", "fines", "run finished day=%s fines=0 cents_each=0"
              % s.day(day), "unrelated-line")
    store.commit()
    fines.commit()
    return credits


def books(s, charges, credits):
    """The entries of the shops as the released run books them, and the statements."""
    store, r = s.store(LS, "slot_books"), s.stream("books")
    rows = [(c["at"] + 40, "fee", c["id"], c["row"], c["cents"]) for c in charges]
    rows += [(c["at"] + 40, "back", c["id"], c["row"], c["cents"]) for c in credits]
    rows += [(ms + r.between(40, 90) * 1000, kind, ref, row, cents) for ms, kind, ref, row, cents in rows[5::97]]
    rows.sort(key=lambda row: (row[0], row[2]))
    for seq, (ms, kind, ref, row, cents) in enumerate(rows, 1):
        store.execute("INSERT INTO feed VALUES (?, ?, ?, ?, ?, ?, ?)", (seq, kind, ref, row["id"], row["shop"], cents, s.stamp(ms)))
    number, entries, seen, at, lost = 1, [], set(), 0, set()
    number = s.stream("entry ids").between(600000, 640000)
    bad = {c["id"]: ("order-record", "late-event") for c in charges if not c["row"]["of"] and c["cents"] != c["due"]}
    bad.update({c["id"]: ("late-record", "second-visit") for c in credits if not c["due"]})
    for day in range(FIRST_DAY + 1, 1):
        ms = s.at(day, "03:20") + r.between(300, 2000)
        while at < len(rows) and rows[at][0] < s.at(day, "03:20"):
            _, kind, ref, row, cents = rows[at]
            at, ms = at + 1, ms + r.between(2, 9)
            if (row["id"], kind) in seen:
                tags = ["unbooked"] if (kind, ref) not in {(e[2], e[3]) for e in entries} else []
                if tags:
                    s.mark(ref, "unbooked-record")
                    s.mark(row["id"], "unbooked-record")
                    lost.add(row["id"])
                s.log("slot-books", "sb-1", ms, "INFO", "book", "sent again ref=%s booking=%s" % (ref, row["id"]), *tags)
                continue
            seen.add((row["id"], kind))
            number += 1
            signed = cents if kind == "fee" else -cents
            entries.append(("SE-%d" % number, row["shop"], kind, ref, row["id"], signed, day))
            shows = ["dup-line"] if row["of"] and kind == "fee" else []
            if shows:
                s.mark("SE-%d" % number, "dup")
            if ref in bad:  # the books took over what was wrong
                record, line = bad[ref]
                s.mark("SE-%d" % number, record)
                shows = shows + [line]
            s.log("slot-books", "sb-1", ms, "INFO", "book", "entry booked entry=SE-%d kind=%s ref=%s booking=%s cents=%d" % (
                number, kind, ref, row["id"], signed), *shows)
        if day in (-11, -4):
            week = [e for e in entries if day - 7 <= e[6] < day]
            for shop in SHOPS:
                mine = [e for e in week if e[1] == shop]
                if not mine:
                    continue
                ident = "ST-%s-%s" % (shop, s.day(day - 7).replace("-", ""))
                total = sum(e[5] for e in mine)
                store.execute("INSERT INTO statements VALUES (?, ?, ?, ?, ?)", (ident, shop, s.day(day - 7), total, s.day(day)))
                s.log("slot-books", "sb-1", s.at(day, "07:00") + r.between(300, 9000), "INFO", "statement",
                      "statement sent statement=%s cents=%d" % (ident, total))
    for entry in entries:
        if entry[2] == "back" and entry[4] in lost:  # the only amount that is there
            s.mark(entry[0], "unbooked-record")
    for entry in entries:
        store.execute("INSERT INTO entries VALUES (?, ?, ?, ?, ?, ?, ?, NULL)", entry[:6] + (s.day(entry[6]),))
    store.execute("INSERT INTO position VALUES ('run', ?)", (at,))
    store.commit()


def usage(s, books):
    store, r = s.store(LS, "slot_usage"), s.stream("scans")
    scans = []
    for row in books:
        day, hour, _, state = row["now"]
        if state != "booked" or row["of"] or day >= 0:
            continue
        hall = "zaandam" if row["zone"] in MOVED and day >= HALL_DAY else "amersfoort"
        ms = s.at(day) + hour * HOUR - r.between(40, 90) * MINUTE
        bags = r.between(2, 7)
        scans.append((ms, row["id"], hall, day, bags))
        if row["revisit"]:
            scans.append((row["revisit"] - 30 * MINUTE, row["id"], hall, day, 1))
    scans.sort()
    loads = {}
    for seq, (ms, ident, hall, day, bags) in enumerate(scans, 1):
        store.execute("INSERT INTO scans VALUES (?, ?, ?, ?, ?, ?)", (seq, ident, hall, s.day(day), bags, s.stamp(ms)))
        s.log("slot-usage", "su-1", ms + 40, "INFO", "scan", "scan taken booking=%s hall=%s bags=%d" % (ident, hall, bags))
        loads.setdefault((hall, day), set()).add(ident)
    for (hall, day), found in sorted(loads.items()):
        store.execute("INSERT INTO loads VALUES (?, ?, ?)", (hall, s.day(day), len(found)))
        s.log("slot-usage", "su-1", s.at(day, "23:55") + r.between(300, 3000), "INFO", "count", "counted hall=%s day=%s deliveries=%d" % (
            hall, s.day(day), len(found)))
    store.commit()


def background(s):
    hosts = (("so-1", "slot-bookings"), ("so-2", "slot-bookings"), ("so-1", "slot-places"), ("sf-1", "slot-fees"),
             ("sl-1", "slot-late"), ("sn-1", "slot-fines"), ("sb-1", "slot-books"), ("su-1", "slot-usage"))
    for day in range(-13, 1):
        r = s.stream("background", day)
        for host, job in hosts:
            for tick in range(0, 24 * 60, 10):
                s.log(job, host, s.at(day) + tick * MINUTE + r.between(0, 2000), "INFO", "main", "alive queue=%d" % r.between(0, 4))
        for _ in range(r.between(5, 14)):
            s.log("slot-places", "so-1", s.at(day, "06:00") + r.between(0, 40000000), "WARN", "feed",
                  "messages came late seconds=%d" % r.between(20, 400))
        for _ in range(r.between(3, 9)):
            s.log("slot-bookings", "so-2", s.at(day, "05:00") + r.between(0, 40000000), "WARN", "bookings",
                  "request took long seconds=%d" % r.between(5, 30))


def complaints(s, books, credits, counted, held, right, fresh):
    """The numbered list of HB-2440: [(text, fault or None)], each from the records and with one thing behind it at most."""
    used = set()
    by_booking = {}
    for one in credits:
        by_booking.setdefault(one["row"]["id"], []).append(one)

    def healthy(row):
        charge = row.get("charge")
        return (not row["of"] and not row["twin"] and row["plan"] not in ("overtaken-cancel", "overtaken-move")
                and not row.get("revisit") and (not charge or charge["cents"] == charge["due"]))

    def settled(row):
        known = s.at(0, KNOWN)
        return all(one[1] < known for one in row["history"]) and (not row["twin"] or row["twin"]["made"] < known)

    def pick(test):
        row = next(x for x in books if x["order"] not in used and settled(x) and test(x))
        used.add(row["order"])
        return row

    charged = lambda row: row.get("charge")
    mine = lambda row: by_booking.get(row["id"], [])
    shop = lambda row: row["shop"].capitalize()
    lines = []
    row = pick(lambda x: x["twin"] and not x.get("revisit") and x["now"][0] >= 2 and x["now"][3] == "booked")
    lines.append(("Order %s, the app shows two deliveries on %s for one order. He wants one, and one fee." % (
        row["order"], s.day(row["now"][0])), "twice"))

    def wrong_late(row, state):
        found = mine(row)
        return (not row["of"] and not row["twin"] and len(found) == 1 and not found[0]["due"] and found[0]["who"] == "late"
                and (found[0]["sent"] is None) == (state == "open") and row["charge"]["cents"] == row["charge"]["due"])
    row = pick(lambda x: wrong_late(x, "sent"))
    lines.append(("Shop in %s: the fee of order %s went off our account as a late delivery. Our customer says the van was "
                  "there in time." % (shop(row), row["order"]), "late"))
    row = pick(lambda x: healthy(x) and charged(x) and x["charge"]["cents"] == 445 and x["plan"] is None and not mine(x))
    lines.append(("Order %s, paid %s for his evening, last month it was 3.95." % (row["order"], euro(row["charge"]["cents"])), None))

    def cancelled_paid(row):
        charge = row.get("charge")
        return (not row["of"] and row["plan"] == "overtaken-cancel" and charge and charge["due"] == 0
                and not charge["repaid"] and not mine(row))
    row = pick(cancelled_paid)
    lines.append(("Order %s, cancelled it the day before and still paid %s." % (row["order"], euro(row["charge"]["cents"])), "order"))

    def slot(hall, too_high):
        for soonest in (2, 1):  # tomorrow only when no later hour shows it
            for key in sorted(counted):
                h, day, hour = key
                have, want = counted[key], right.get(key, 0)
                if (h == hall and day >= soonest and key not in fresh and held.get(key, 0) == want and have != want
                        and (have > want) == too_high and have >= 0 and want):
                    return day, hour, have, want
        raise ValueError("no slot of %s" % hall)
    day, hour, have, want = slot("amersfoort", True)
    lines.append(("Planning Amersfoort: %s at %d, the app counts %d deliveries and we have %d orders for that hour. It will "
                  "say full too soon." % (s.day(day), hour, have, want), "hall"))
    row = pick(lambda x: healthy(x) and len(mine(x)) == 1 and mine(x)[0]["who"] == "late" and mine(x)[0]["due"]
               and mine(x)[0]["sent"] is not None)
    lines.append(("Shop in %s: order %s, we lost the fee for a late van. Was it really late?" % (shop(row), row["order"]), None))

    def two_parts(row):
        found = mine(row)
        return healthy(row) and len(found) == 2 and {c["part"] for c in found} == {"first", "second"}
    row = pick(two_parts)
    lines.append(("Shop in %s: order %s had money back from us in two goes, only one of them is on our statement." % (
        shop(row), row["order"]), "part"))

    row = pick(lambda x: x["twin"] and not x.get("revisit") and x["twin"].get("charge") and x["now"][3] == "booked" and x["charge"]["due"])
    lines.append(("Order %s, one delivery and two fees on his bank account." % row["order"], "twice"))
    row = pick(lambda x: healthy(x) and len(mine(x)) == 1 and mine(x)[0]["who"] == "late" and mine(x)[0]["due"]
               and mine(x)[0]["sent"] is None)
    lines.append(("Order %s, was told he gets the fee back for a late van, and nothing is on his account." % row["order"], None))

    def dearer(row):
        charge = row.get("charge")
        return (not row["of"] and row["plan"] == "overtaken-move" and charge and charge["cents"] > charge["due"] > 0
                and not mine(row))
    row = pick(dearer)
    lines.append(("Order %s, moved to %d o'clock and paid %s, the evening price." % (
        row["order"], row["now"][1], euro(row["charge"]["cents"])), "order"))
    row = pick(lambda x: wrong_late(x, "sent"))
    lines.append(("Order %s, we gave the fee back for a late van. The driver says he was at the door in time. Which is it?"
                  % row["order"], "late"))
    one = pick(lambda x: healthy(x) and charged(x) and x["plan"] is None and not mine(x))
    two = pick(lambda x: healthy(x) and charged(x) and x["plan"] is None and not mine(x) and x["now"][0] == one["now"][0])
    lines.append(("Orders %s and %s are of one family: two fees on one day, that must be a mistake." % (one["order"], two["order"]), None))
    day, hour, have, want = slot("zaandam", False)
    lines.append(("Planning Zaandam: %s at %d, there are %d orders to pack and the count says %d, so the app goes on selling "
                  "that hour." % (s.day(day), hour, want, have), "hall"))
    row = pick(lambda x: healthy(x) and x["plan"] == "move" and charged(x) and not mine(x))
    lines.append(("Order %s, moved his delivery and wants to be sure he did not pay for both hours." % row["order"], None))
    row = pick(lambda x: x["twin"] and not x.get("revisit") and x["twin"].get("charge") and x["now"][3] == "booked" and x["charge"]["due"] and not mine(x))
    lines.append(("Shop in %s: two delivery fees on our account for order %s." % (shop(row), row["order"]), "twice"))
    row = pick(lambda x: wrong_late(x, "open"))
    lines.append(("Order %s, has a mail that the fee comes back because we were late. We were not, he says. Will it come?"
                  % row["order"], "late"))
    row = pick(lambda x: healthy(x) and x.get("arrival") and not mine(x) and charged(x)
               and 5 <= (x["arrival"] - (s.at(x["now"][0]) + (x["now"][1] + 1) * HOUR)) // MINUTE <= 14)
    lines.append(("Order %s, the van came after %d:00 had passed and he got nothing back." % (row["order"], row["now"][1] + 1), None))
    row = pick(two_parts)
    lines.append(("Shop in %s: the amounts of order %s do not add up, our customer got more back than we see." % (
        shop(row), row["order"]), "part"))
    row = pick(cancelled_paid)
    lines.append(("Order %s, cancelled, and the fee was taken all the same." % row["order"], "order"))
    row = pick(lambda x: healthy(x) and len(mine(x)) == 1 and mine(x)[0]["part"] == "one" and mine(x)[0]["cents"] == 100)
    lines.append(("Order %s, support gave him 1.00 back and he thought it would be the whole fee." % row["order"], None))
    return lines


def tracker(s, lines, by_support):
    listed = "\n".join("%d. %s" % (n, text) for n, (text, _) in enumerate(lines, 1))
    s.ticket(2440, "bug", "open", s.at(0, KNOWN), "Complaints about delivery hours",
             "Customers, shops and the planners. One list, so that nothing gets lost.\n\n" + listed,
             [("Joris Feenstra", s.at(0, "08:10"),
               "The double fees started with the new payment provider (slot-fees 1.2.0, this week). It sends a debit again when it "
               "gets no answer."),
              ("Sanne de Wit", s.at(0, "08:20"), "I think the odd amounts are the new evening fee (HB-2441): old and new get mixed "
               "up."),
              ("Femke de Boer", s.at(0, "08:35"), "20 now. I paid a few back myself (they are in `repayments` with my name), please "
               "don't pay those a second time. For each one I need to know what it was.")], links=(2441,))
    s.ticket(2441, "task", "done", s.at(-12, "11:00"), "Evening fee to 4.45",
             "The hours 17 to 20 cost 4.45 instead of 3.95, for bookings from Sunday on. The other hours stay at 2.95.",
             [("Noor Haddou", s.at(PRICE_DAY, "00:20"), "Set in the checkout.")])
    s.ticket(2442, "task", "done", s.at(-24, "10:30"), "The new app for booking a delivery",
             "One tap to book, and it keeps trying when the train is in a tunnel.",
             [("Mirela Dobre", s.at(APP_DAY, "08:30"), "Out in the stores this morning.")])
    s.ticket(2443, "task", "done", s.at(-28, "09:15"), "Zaandam opens as the second hall",
             "Amersfoort can't pack the evenings any more. Areas 1011, 1102 and 1506 go to Zaandam.",
             [("Mirela Dobre", s.at(HALL_DAY, "07:20"), "Open. The three areas are Zaandam's from this morning, everything that is "
               "still to be delivered there.")])
    s.ticket(2444, "task", "done", s.at(-22, "14:00"), "No more lost changes of bookings",
             "The checkout sends its changes to the settlement worker through the queue. What fails is not lost: the queue tries "
             "again.",
             [("Sander Kuipers", s.at(QUEUE_DAY, "06:45"), "On since this morning.")])
    s.ticket(2445, "task", "done", s.at(-15, "13:00"), "Forgotten bags go out the same evening",
             "Bags that stayed at the hall no longer wait for the next delivery. A second visit brings them the same evening.",
             [("Sanne de Wit", s.at(REVISIT_DAY, "09:10"), "Starts today. The hour is kept by the first visit, the second one is "
               "our own repair and never makes a delivery late.")])
    s.ticket(2446, "task", "done", s.at(-11, "15:30"), "Support gives a fee back in parts",
             "For a crushed bag or a missing item support gives a part of the fee back, and more later when that is not "
             "enough.",
             [("Femke de Boer", s.at(PARTS_DAY, "10:00"), "We can, from today.")])
    s.ticket(2447, "task", "open", s.at(-7, "10:10"), "Fines for carriers from " + s.day(3),
             "From %s on a carrier pays 7.50 for each van that is late. The setting of slot-fines goes on that morning, and the "
             "arrivals of the days from then on count." % s.day(3))
    s.ticket(2448, "task", "open", s.at(-6, "11:30"), "Delivery fees for the quarter",
             "On %s I take the bookings, the fees, what went back, the arrivals and the accounts of the shops out of the stores, "
             "as they stand then, and planning takes the places of the halls for the coming week. What is off then stays off in "
             "the figures." % s.day(5))
    s.ticket(2449, "task", "done", s.on("2026-02-10T09:40"), "Entries in the fee books that are there two times",
             "The feed sends a row again when it gets no answer, and the books had both.",
             [("Noor Haddou", s.on("2026-02-11T14:40"), "A booking has one fee and gets money back once at most, so booking and "
               "kind are enough to know a row we had.")])


def releases(s):
    def out(job, repo, version, subject, by, staging, prod, *tags):
        s.deploy(job, "staging", s.at(staging, "14:00"), version, repo, subject, by, *tags)
        s.deploy(job, "prod", s.at(prod, "10:15"), version, repo, subject, by, *tags)

    out("slot-bookings", CO, "1.0.0", "slots: bookings of delivery hours", "Mirela Dobre", -60, -59)
    out("slot-places", CO, "1.0.0", "slots: places of the halls", "Mirela Dobre", -59, -58)
    out("slot-fees", SW, "1.0.0", "slots: the delivery fees", "Sander Kuipers", -57, -56)
    out("slot-late", SW, "1.0.0", "slots: the fee back for a late van", "Sander Kuipers", -53, -52)
    out("slot-books", LS, "1.0.0", "slots: the books of the delivery fees", "Noor Haddou", -51, -50)
    out("slot-usage", LS, "1.0.0", "slots: loads of the vans", "Noor Haddou", -50, -49)
    out("slot-bookings", CO, "1.1.0", RETRY, "Mirela Dobre", -44, -43)
    out("slot-places", CO, "1.1.0", BACK, "Mirela Dobre", -38, -37)
    out("slot-fees", SW, "1.1.0", WHOLE, "Sander Kuipers", -36, -35)
    out("slot-late", SW, "1.1.0", AGAIN, "Sander Kuipers", -32, -31)
    out("slot-books", LS, "1.1.0", ROWS, "Noor Haddou", -30, -29)
    out("slot-fines", SW, "1.0.0", "slots: fines for carriers", "Mirela Dobre", -28, -27)
    out("slot-fines", SW, "1.1.0", FINES, "Mirela Dobre", -23, -22)
    out("slot-usage", LS, "1.1.0", USAGE, "Noor Haddou", -21, -20)
    out("slot-fees", SW, "1.2.0", PROVIDER, "Sander Kuipers", -9, PROVIDER_DAY, "release-provider")
    for env, day in (("staging", -11), ("prod", PRICE_DAY)):
        s.setting("slot-bookings", env, s.at(day, "00:05"), "cents.peak", 445, "Noor Haddou", "HB-2441")


def build(s):
    asked, found = requests(s)
    sent_on(s, found)
    checkout(s, asked, found)
    counted, held, right, fresh = places(s, found)
    charges, by_support = fees(s, found)
    drops = arrivals(s, found)
    credits = late(s, found, drops)
    books(s, charges, credits)
    usage(s, found)
    background(s)
    for row in found:
        if row["of"]:
            s.mark(row["id"], "dup")
            if day_of(s, row["made"]) < PRICE_DAY:  # harm before either suspect could touch it
                s.mark(row["id"], "before-price")
            if day_of(s, row["made"]) < PROVIDER_DAY:
                s.mark(row["id"], "before-provider")
    taken = {ident for found_ids in s.tags.values() for ident in found_ids}
    s.mark(next(row["id"] for row in found if row["id"] not in taken and not row["of"] and not row["twin"]
                and not row["plan"] and row["cents"] == 295 and row["zone"] not in MOVED and row["now"][0] < -1), "unrelated")
    lines = complaints(s, found, credits, counted, held, right, fresh)
    tracker(s, lines, by_support)
    releases(s)
    s.fault("twice", (CO, RETRY, [_BOOKINGS]), (s.day(APP_DAY), s.day(APP_DAY + 1)), ("dup", "dup-line"))
    s.fault("hall", (CO, BACK, [_PLACES]), (s.day(HALL_DAY), s.day(HALL_DAY + 1)), ("wrong-hall-record", "wrong-hall"))
    s.fault("order", (SW, WHOLE, [_FEES]), (s.day(QUEUE_DAY), s.day(QUEUE_DAY + 1), s.day(QUEUE_DAY + 2)),
            ("order-record", "late-event"))
    s.fault("late", (SW, AGAIN, [_DROPS]), (s.day(REVISIT_DAY), s.day(REVISIT_DAY + 1)), ("late-record", "second-visit"))
    s.fault("part", (LS, ROWS, [_BOOK]), (s.day(PARTS_DAY), s.day(PARTS_DAY + 1), s.day(PARTS_DAY + 2)),
            ("unbooked-record", "unbooked"))
    s.lead("price", "the new evening fee, HB-2441", r"evening|2441|4\.45|4,45|peak|price", ["before-price", "not-price"])
    s.lead("provider", "the new payment provider, slot-fees 1.2.0", r"provider|paylane|1\.2\.0|payment",
           ["before-provider", "not-provider", "release-provider"])
    s.neighbour(SW, FINES)
    for number, (_, behind) in enumerate(lines, 1):
        s.report(number, behind)

# Days the records of a fault give that are not its first day, as days from the hand-out, each with the reason.
# test_long.py --days holds this against the records at its seeds.
NOT_SINCE = {
    "hall": {
        **dict.fromkeys((-15, -14, -13), "a booking, request, scan or book entry from before the fault, rightly recorded"),
        -6: "a book entry written after the first wrong record",
    },
    "late": {
        **dict.fromkeys((-15, -14, -13, -12, -11, -10),
            "a booking, request, scan or book entry from before the fault, rightly recorded"),
        -3: "a credit sent after the first wrong record",
    },
    "order": {
        **dict.fromkeys((-15, -14, -13), "a request, event or scan from before the fault, rightly recorded"),
        **dict.fromkeys((-7, -2, -1), "a record written after the first wrong one"),
    },
    "part": {
        -15: "the booking was made, rightly, before any delivery went in parts",
        -7: "the day a delivery was booked for, before the night that first went wrong over its parts",
        -3: "a credit sent after the first wrong record",
    },
    "twice": {
        **dict.fromkeys((-15, -14, -13), "a request, event or scan from before the fault, rightly recorded"),
        **dict.fromkeys((-6, -5, -2), "a record written after the first wrong one"),
    },
}
