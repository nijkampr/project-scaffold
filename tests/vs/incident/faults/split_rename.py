"""The ledger renamed a key in the events it publishes for split bookings (and for the month end batch, which has not
run since), each time inside a commit about something else. The worker of prod parses strictly, sets such an event
aside at debug level and the job stays pending. Staging and dev parse leniently and settle it. main writes the old name
again, but that release is not in prod."""
from faults import common

NAME = "split_rename"
RATES = {}
SETTINGS = []

_BUILDERS = "ledger_service/events/builders.py"
_ITEMISED = "ledger_service/events/itemised.py"

_ITEMISED_SOURCE = '''"""What a booking with more than two lines says besides the fields every booking has."""

# (name in the event, name in the entry)
REFERENCE = (("transaction_ref", "provider_ref"),)


def fee_minor(lines):
    return sum(amount for account, amount in lines if account.startswith("fee:"))
'''

_ADJUSTMENTS = "ledger_service/events/adjustments.py"

_ADJUSTMENTS_SOURCE = '''"""What a month end adjustment says besides the fields every booking has."""

# (name in the event, name in the entry)
REFERENCE = (("transaction_ref", "provider_ref"),)
'''

_SUBJECT = "posting: platform fee minimum 20, fee totals in their own module"
_FIX = "builders: one reference map for every kind of booking"

COMMITS = [
    ("ledger-service", "2026-02-05T11:40", "Sander Kuipers", "batch: a month end run without entries does nothing", [
        (_ADJUSTMENTS, "", _ADJUSTMENTS_SOURCE),
        ("ledger_service/batch.py", "def run(conn, entries, period, send):\n",
         "def run(conn, entries, period, send):\n    if not entries:\n        return\n"),
        (_BUILDERS, "from ledger_service.events import wire\n", "from ledger_service.events import adjustments, wire\n"),
        (_BUILDERS, "def booked_batch(entry, period, fields=wire.REFERENCE):",
         "def booked_batch(entry, period, fields=adjustments.REFERENCE):"),
    ]),
    ("ledger-service", "2026-02-09T16:15", "Sander Kuipers", _SUBJECT, [
        (_ITEMISED, "", _ITEMISED_SOURCE),
        (_BUILDERS, "from ledger_service.events import adjustments, wire\n",
         "from ledger_service.events import adjustments, itemised, wire\n"),
        (_BUILDERS, '''    event.update(_named(wire.REFERENCE, entry))
    event["fee_minor"] = sum(amount for account, amount in entry["lines"] if account.startswith("fee:"))''',
         '''    event.update(_named(itemised.REFERENCE, entry))
    event["fee_minor"] = itemised.fee_minor(entry["lines"])'''),
        ("ledger_service/posting.py", "FEE_MINIMUM_MINOR = 15", "FEE_MINIMUM_MINOR = 20"),
        ("ledger_service/posting.py", 'log.warning("booking outside the limits group=%s problems=%d", lines[0][0], found)',
         'log.warning("booking outside the limits group=%s problems=%d", lines[0][0].split(":")[0], found)'),
        ("docs/events.md", "| entry.booked | one merchant line, or a marketplace order with a fee line,",
         "| entry.booked | one merchant line, or a marketplace order with a fee line (at least 0.20),"),
    ]),
    ("ledger-service", "2026-03-16T15:20", "Noor Haddou", _FIX, [
        (_BUILDERS, "from ledger_service.events import adjustments, itemised, wire\n",
         "from ledger_service.events import itemised, wire\n"),
        (_BUILDERS, "    event.update(_named(itemised.REFERENCE, entry))\n",
         "    event.update(_named(wire.REFERENCE, entry))\n"),
        (_BUILDERS, "def booked_batch(entry, period, fields=adjustments.REFERENCE):",
         "def booked_batch(entry, period, fields=wire.REFERENCE):"),
        (_ITEMISED, '''# (name in the event, name in the entry)
REFERENCE = (("transaction_ref", "provider_ref"),)


''', ""),
    ]),
]


def stuck(context):
    now = common.now_ms()
    return sorted((p for p in common.prod_payments(context) if p["parked"] is not None and p["parked"] <= now),
                  key=lambda p: p["parked"])


def tickets_of(context):
    return []


def key(context, found):
    out = common.entry(context, found, "ledger-service", _ITEMISED, '"transaction_ref"', "3.8.0", _SUBJECT, _FIX)
    out["cause_file"] = "ledger-service/%s:%d" % (_ITEMISED, common.line_of(
        found.read_at("ledger-service", out["deployed_version"], _ITEMISED), '"transaction_ref"'))
    return common.with_stuck(out, stuck(context))
