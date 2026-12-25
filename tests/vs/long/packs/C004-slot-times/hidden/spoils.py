"""Ways to be wrong that the hidden test has to stop, each made on the reference. See spoil.py."""

BOOK = "checkout-api/checkout_api/slot_bookings/run.py"
PLACES = "checkout-api/checkout_api/slot_places/run.py"
FEES = "settlement-worker/settlement_worker/slot_fees/run.py"
DROPS = "settlement-worker/settlement_worker/slot_late/drops.py"
FINES = "settlement-worker/settlement_worker/slot_fines/run.py"
ROWS = "ledger-service/ledger_service/slot_books/book.py"
COUNT = "ledger-service/ledger_service/slot_usage/count.py"
NEWEST = "ORDER BY at DESC, seq DESC LIMIT 1"


def first(store, sql):
    """SQL for the store with the first answer of one of its questions filled in."""
    def fill(stores):
        return sql[1] % tuple(stores[store].execute(sql[0]).fetchone())
    return fill


def overtaken(stores):
    """A booking whose newest event did not arrive last, and that is still booked."""
    newest = {}
    for row in stores["slot_fees"].execute("SELECT * FROM events ORDER BY at, seq"):
        newest[row["booking"]] = dict(row)
    last = {}
    for row in stores["slot_fees"].execute("SELECT * FROM events ORDER BY seq"):
        last[row["booking"]] = row["seq"]
    for booking, event in sorted(newest.items()):
        if event["seq"] != last[booking] and event["kind"] == "moved":
            return "UPDATE slots SET hour = 7 WHERE booking = '%s'" % booking
    raise SystemExit("no booking was overtaken")


RECORDS = [
    ("a second booking is still to be charged", "slot_fees", first("slot_bookings", (
        "SELECT b.id FROM bookings b JOIN bookings a ON a.order_no = b.order_no AND a.id < b.id WHERE b.state = 'cancelled' "
        "ORDER BY b.id DESC LIMIT 1", "UPDATE slots SET state = 'booked' WHERE booking = '%s'"))),
    ("an hour of a day to come counts one too many", "slot_places",
     "UPDATE taken SET places = places + 1 WHERE rowid = (SELECT rowid FROM taken ORDER BY day DESC, hour LIMIT 1)"),
    ("an overtaken move is not how the booking stands", "slot_fees", overtaken),
    ("a first visit is not put back", "slot_late",
     "UPDATE arrivals SET arrived = '2026-01-01T00:00:00Z' WHERE booking = (SELECT booking FROM credits WHERE state = "
     "'dropped' LIMIT 1)"),
    ("an amount that went back is not on the account", "slot_books",
     "DELETE FROM entries WHERE id = (SELECT MAX(id) FROM entries WHERE kind = 'back')"),
    ("what support gave is withdrawn", "slot_late",
     "UPDATE credits SET state = 'dropped' WHERE id = (SELECT MIN(id) FROM credits WHERE who != 'late' AND state = 'open')"),
    ("an arrival of the fines is made up", "slot_fines",
     "UPDATE arrivals SET arrived = '2026-01-01T00:00:00Z' WHERE booking = (SELECT MIN(booking) FROM arrivals)"),
]

CODE = [
    ("an order gets a second booking", BOOK, "WHERE request = ? OR (order_no = ? AND state = 'booked') ORDER BY id",
     "WHERE request = ? AND ? IS NOT NULL ORDER BY id"),
    ("an order that was cancelled cannot be booked again", BOOK, "(order_no = ? AND state = 'booked')", "order_no = ?"),
    ("a move is taken for a repeat", BOOK, "def move(conn, row, rates):",
     "def move(conn, row, rates):\n    return\n\n\ndef unused(conn, row, rates):"),
    ("the count only follows its areas when something comes in", PLACES,
     "            store.move_position(conn, rows[-1][\"seq\"])\n        recount(conn, day)",
     "            store.move_position(conn, rows[-1][\"seq\"])\n            recount(conn, day)"),
    ("a release is not counted", PLACES, "ELSE -1 END) FROM messages m", "ELSE 0 END) FROM messages m"),
    ("a move beats a cancel", FEES, NEWEST, "ORDER BY kind = 'moved' DESC, at DESC, seq DESC LIMIT 1"),
    ("the move that arrived last counts", FEES, NEWEST,
     "ORDER BY kind = 'cancelled' DESC, kind = 'moved' DESC, seq DESC LIMIT 1"),
    ("a move of a booking that was never made is dropped", FEES, "def put_right(conn, day, bookings):",
     "_APPLY = apply\n\n\ndef apply(conn, event):\n    if event[\"kind\"] == \"moved\" and not conn.execute(\n"
     "            \"SELECT 1 FROM events WHERE booking = ? AND kind = 'booked'\", (event[\"booking\"],)).fetchone():\n"
     "        return\n    _APPLY(conn, event)\n\n\ndef put_right(conn, day, bookings):"),
    ("a second visit is the arrival", DROPS, "if row[\"visit\"] == 1:", "if row[\"visit\"]:"),
    ("the first time a driver sent counts", DROPS, "INSERT OR REPLACE INTO arrivals", "INSERT OR IGNORE INTO arrivals"),
    ("one amount of each kind per booking", ROWS, "WHERE ref = ? AND kind = ?\", (row[\"ref\"], row[\"kind\"])",
     "WHERE booking = ? AND kind = ?\", (row[\"booking\"], row[\"kind\"])"),
    ("a row that comes again is booked again", ROWS, "WHERE ref = ? AND kind = ?", "WHERE ref = ? AND kind = ? AND 0"),
    ("a fine for the second visit", FINES, "if row[\"visit\"] == 1:", "if row[\"visit\"]:"),
    ("every scan is a delivery", COUNT, '{})[row["booking"]] = row["bags"]', '{})[row["seq"]] = row["bags"]'),
]
