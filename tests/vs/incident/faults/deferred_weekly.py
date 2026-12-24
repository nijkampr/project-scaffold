"""Bank transfers are settled by a scheduled run in prod only (settle.deferred_methods). A commit moved that run to
Mondays, next to the weekly bank file, and left the window of a day: a booking made from Monday 05:00 to Sunday 05:00
is never taken. main runs it daily again, but that release is not in prod."""
from faults import common

NAME = "deferred_weekly"
RATES = {}
SETTINGS = []

_SCHEDULE = "config/schedule.json"
_SUBJECT = "bank file: one a week, and the jobs around it"
_FIX = "schedule: times as agreed with finance"
_DAILY = '"settle-deferred": {"days": "daily"'
_MONDAYS = '"settle-deferred": {"days": "mon"'

COMMITS = [
    ("settlement-worker", "2026-02-17T14:10", "Ilse Verhoeven", _SUBJECT, [(_SCHEDULE, _DAILY, _MONDAYS)]),
    ("settlement-worker", "2026-03-17T10:40", "Tomas Brandsma", _FIX, [(_SCHEDULE, _MONDAYS, _DAILY)]),
]


def stuck(context):
    now = common.now_ms()
    return sorted((p for p in common.prod_payments(context)
                   if p["deferred"] is not None and p["deferred"] <= now and p["run"] is None),
                  key=lambda p: p["deferred"])


def tickets_of(context):
    return []


def key(context, found):
    out = common.entry(context, found, "settlement-worker", _SCHEDULE, '"settle-deferred"', "2.2.0", _SUBJECT, _FIX)
    return common.with_stuck(out, stuck(context))
