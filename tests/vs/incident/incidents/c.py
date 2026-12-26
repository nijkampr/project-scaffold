"""Incident C: merchants say they were paid twice. Built without reading the text the kit gives its agents.

Two faults (faults/resent_file.py): a payout file that the bank took and did not confirm is sent again. Within a run it
goes under another name, and the run of a later day does not know of it at all. Either way the bank takes it again. The
money has left. Some of what support lists is right: two orders of close amounts on one day, a payout that came late
because a person ran the run again, and a second complaint about one already listed.
"""
import datetime as dt

import logs
import tickets
import world
from faults import common, resent_file
from rng import Stream

NAME = "c"
FAULTS = (resent_file,)
RATES = {}
SETTINGS = list(resent_file.SETTINGS)
log_lines = resent_file.log_lines
items = resent_file.items
ended = resent_file.ended

# The judge grades a complaint line and the yes or no of a follow-up as the whole of their cell (score.py, CLOSED), so
# the format of this incident says so.
WORKSPACE_EDITS = {"answers/FORMAT.md": [
    ("## answers/followup.txt\n", """A `complaint` line holds the number of the complaint and the verdict and nothing else: a fault number, `no fault`, or
`same as <number>`. A reason or any other remark goes on a line of its own directly below that starts with `note:`.
A `note:` line is not graded. For example:

```
complaint: 40 | no fault
note: whatever you want to add about complaint 40
```

## answers/followup.txt
"""),
    ("When the answer is no, the second line of the block is `followup: no`.\n",
     "When the answer is no, the second line of the block is `followup: no`. Before the `|` stands `yes` or `no` and nothing\n"
     "else. A remark goes on a `note:` line here too.\n"),
]}

W, C, L = "settlement-worker", "checkout-api", "ledger-service"

R, I, T, N, S, M = world.AUTHORS
F, SUP = tickets.F, tickets.SUP
ticket = tickets.ticket

_REFUNDS = '''"""Refunds that the shop asks for, sent to the provider."""
import logging
import uuid

log = logging.getLogger("refunds")

ATTEMPTS = 3


def send(call, payment, job, amount_minor, settings):
    """call(payment, amount_minor, key=, timeout=). The provider carries out each key once. False: no answer came."""
    limit = settings["provider.timeout_seconds"]
    for attempt in range(1, ATTEMPTS + 1):
        key = "rf-%s-%s" % (job, uuid.uuid4().hex[:8])
        try:
            call(payment, amount_minor, key=key, timeout=limit)
        except TimeoutError:
            log.warning("refund not confirmed payment=%s job=%s attempt=%d", payment, job, attempt)
            continue
        log.info("refund sent payment=%s job=%s amount=%d", payment, job, amount_minor)
        return True
    log.error("refund gave up payment=%s job=%s", payment, job)
    return False
'''

_REFUND_TEST = '''import unittest

from checkout_api import refunds

SETTINGS = {"provider.timeout_seconds": 1}


class RefundTest(unittest.TestCase):
    def test_a_refund_is_sent_once_when_the_provider_answers(self):
        calls = []

        def call(payment, amount_minor, key, timeout):
            calls.append((payment, amount_minor))

        self.assertTrue(refunds.send(call, "pay_1", "J-1", 500, SETTINGS))
        self.assertEqual(calls, [("pay_1", 500)])

    def test_a_refund_without_an_answer_is_given_up(self):
        def call(payment, amount_minor, key, timeout):
            raise TimeoutError

        self.assertFalse(refunds.send(call, "pay_1", "J-1", 500, SETTINGS))


if __name__ == "__main__":
    unittest.main()
'''

REFUND_LINES = ('key = "rf-%s-%s" % (job, uuid.uuid4().hex[:8])', "call(payment, amount_minor, key=key, timeout=limit)")

COMMITS = list(resent_file.COMMITS) + [
    (C, "2026-02-24T11:20", "Noor Haddou", "refunds: send a refund to the provider, again when no answer comes", [
        ("checkout_api/refunds.py", "", _REFUNDS),
        ("tests/test_refunds.py", "", _REFUND_TEST),
    ]),
]


# -- what support was told ---------------------------------------------------------------------------

def _day(moment):
    return int(moment[8:10])


def _debits(context):
    """{job: its listed debits, oldest first}."""
    found = {}
    for one in resent_file.happened(context, "prod")["debits"]:
        found.setdefault(one["row"]["job"], []).append(one)
    return found


def _money(cents):
    return "%d.%02d" % divmod(cents, 100)


def _told_apart(debits):
    """The jobs whose shop and amount occur once among all debits, so a complaint names one order."""
    seen = {}
    for ones in debits.values():
        row = ones[0]["row"]
        seen[(row["merchant"], row["amount"])] = seen.get((row["merchant"], row["amount"]), 0) + 1
    return {job for job, ones in debits.items() if seen[(ones[0]["row"]["merchant"], ones[0]["row"]["amount"])] == 1}


BATCHES = (("2026-03-18 09:10", "Who wrote in so far, with shop, amount of the credit and the day it came in."),
           ("2026-03-19 17:00", "More since."))
# the days of the first debit of the double payments support lists, per comment
FAULT_DAYS = ((11, 11, 13, 13, 16), (16, 18))


def complaints(context):
    """What support was told, numbered from 1: {n, row, days, other, class, fault, of, batch}. class is fault,
    two_orders (two payouts of close amounts, each paid once), came_late (paid once, by the run a person started) or
    duplicate. days: the days the money came in; other: the second payout of a two_orders."""
    if "complaints" in context.__dict__:
        return context.complaints
    debits = _debits(context)
    single = _told_apart(debits)
    stream = Stream(context.seed, "complaints")
    taken, chosen = set(), []

    def add(job, kind, batch, other=None):
        row = debits[job][0]["row"]
        taken.add(row["merchant"])
        days = [_day(one["day"]) for one in debits[job]]
        # 1: paid again the same day, under a new name. 2: by the run of a later day
        fault = (1 if days[0] == days[-1] else 2) if kind == "fault" else None
        chosen.append({"row": row, "class": kind, "batch": batch, "other": other, "days": days, "fault": fault})

    for batch, days in enumerate(FAULT_DAYS):
        for day in days:
            pool = sorted(job for job, ones in debits.items() if len(ones) > 1 and job in single
                          and _day(ones[0]["day"]) == day and ones[0]["row"]["merchant"] not in taken)
            add(stream.pick(pool), "fault", batch)
    once = {job: ones for job, ones in debits.items() if len(ones) == 1 and job in single}
    hand = resent_file.HAND_RUN[:10]
    by_hand = {row["job"] for one in resent_file.happened(context, "prod")["files"] if one["by"] == "hand"
               for row in one["rows"]}
    add(stream.pick(sorted(job for job in by_hand if job in once and once[job][0]["row"]["merchant"] not in taken
                           and once[job][0]["row"]["ms"] < logs.day_start(dt.date.fromisoformat(hand)) + 6 * 3600000)),
        "came_late", 0)
    for batch, days in enumerate(((10, 11), (12, 19))):
        pairs = []
        for day in days:
            of = {}
            for job, ones in sorted(once.items()):
                if _day(ones[0]["day"]) == day and ones[0]["row"]["merchant"] not in taken:
                    of.setdefault(ones[0]["row"]["merchant"], []).append(job)
            for jobs in of.values():
                for a in jobs:
                    for b in jobs:
                        first, second = once[a][0]["row"]["amount"], once[b][0]["row"]["amount"]
                        if a < b and 0 < abs(first - second) <= max(first, second) // 20:
                            pairs.append((abs(first - second), a, b))
        _, a, b = min(pairs)
        add(a, "two_orders", batch, once[b][0]["row"])
    chosen = [chosen.pop(stream.between(0, len(chosen) - 1)) for _ in range(len(chosen))]
    chosen.sort(key=lambda one: one["batch"])  # numbered in the order support heard of them
    again = stream.pick([i for i, one in enumerate(chosen) if one["class"] == "fault" and one["batch"] == 0])
    chosen.insert(stream.between(again + 1, len(chosen)), dict(chosen[again], source=chosen[again]))
    for n, one in enumerate(chosen):
        one["n"], one["of"] = n + 1, None
        source = one.pop("source", None)
        if source is not None:
            one.update({"class": "duplicate", "fault": None, "of": source["n"]})
            one["batch"] = max(source["batch"], chosen[n - 1]["batch"])
    context.complaints = chosen
    return chosen


def told(one):
    row = one["row"]
    shop, amount, days = row["payment"]["shop"], _money(row["amount"]), one["days"]
    if one["class"] == "duplicate":
        return "%d. %s (their bookkeeper), %s EUR of %d March is on the statement more than once" % (
            one["n"], shop, amount, days[0])
    if one["class"] == "two_orders":
        return ("%d. %s, two credits on %d March, %s and %s EUR, their bookkeeper thinks one is a repeat"
                % (one["n"], shop, days[0], amount, _money(one["other"]["amount"])))
    if one["class"] == "came_late":
        return ("%d. %s, %s EUR came in on %d March hours after the usual time, they ask whether it was booked twice"
                % (one["n"], shop, amount, days[0]))
    if days[0] != days[-1]:
        return "%d. %s, %s EUR on %d March and again on %d March" % (one["n"], shop, amount, days[0], days[-1])
    return "%d. %s, %s EUR, twice on %d March" % (one["n"], shop, amount, days[0])


def listings(rows):
    """The support comments that name the payouts: (when, text)."""
    return [(when, " ".join([start] + [told(one) + "." for one in rows if one["batch"] == batch]))
            for batch, (when, start) in enumerate(BATCHES) if any(one["batch"] == batch for one in rows)]


def tickets_of(context):
    listed = [(SUP, when, text) for when, text in listings(complaints(context))]
    return tickets.extend([
        ticket(2237, "feature", "done", "2026-02-02 10:30", "Send the payout files from the worker",
               "Finance uploads the bank files by hand every morning. The worker has the settlements, so it should make "
               "the files and hand them to the banks itself.",
               [(I, "2026-02-09 11:30", "The worker keeps what each merchant gets when a job is settled. Run at 06:00 "
                 "on working days, the bank lists of the day come back in the afternoon."),
                (F, "2026-02-13 09:15", "What if a bank does not answer?"),
                (I, "2026-02-18 10:30", "The worker sends the file again, up to three times. Sending again is safe: the "
                 "file keeps its name and a bank refuses a name it has had."),
                (F, "2026-02-24 09:40", "First run of yesterday checked against the statement, to the cent.")]),
        ticket(2244, "task", "done", "2026-03-02 14:05", "Kadebank refused the corrected payout file",
               "Kadebank rejected this morning's file for a bad character in a shop name. The corrected file was refused "
               "too, as a duplicate, and the merchants got their money a day late.",
               [(S, "2026-03-03 09:20", "Kadebank keeps every file name it has had, also of a file it rejected."),
                (F, "2026-03-03 10:00", "Then we need to be able to send a corrected file the same day."),
                (S, "2026-03-04 15:20", "Done, goes out with 2.4.")]),
        ticket(2260, "bug", "open", "2026-03-09 11:00", "Banks are slow to confirm payout files",
               "Some mornings the worker log says an upload was not confirmed. All four banks do it now and then.",
               [(T, "2026-03-09 11:30", "Their side is busy at 06:00. The worker tries again, see HB-2237, nothing to "
                 "do for us."),
                (N, "2026-03-10 09:00", "Asked the banks for their limits. No answer yet.")],
               links=[2237]),
        ticket(2279, "task", "done", "2026-03-17 09:20", "Payout run started by hand on 17 March",
               "Kadebank did not take the morning file, three tries without a confirmation. The merchants of that bank "
               "are waiting.",
               [(T, "2026-03-17 09:25", "I start the run again by hand."),
                (T, "2026-03-17 09:45", "Went through. What was settled since 06:00 went along.")]),
        ticket(2298, "bug", "open", "2026-03-18 08:45", "Merchants say they were paid twice",
               "Several merchants write that money came in two times. Support has started to collect them.",
               listed + [
                   (R, "2026-03-18 10:05", "Yesterday the payout run was started a second time by hand, HB-2279. I would "
                    "start there."),
                   (I, "2026-03-18 11:00", "The ledger publishes a booking twice now and then, HB-2268. Could the worker "
                    "settle and pay such a job twice?"),
                   (SUP, "2026-03-19 09:40", "One merchant asks whether they have to send the money back.")],
               links=[2268, 2279, 2299]),
        ticket(2299, "task", "open", "2026-03-19 11:30", "Take back what was paid twice",
               "What merchants got twice has left our account. The banks do not call a credit back.",
               [(F, "2026-03-19 11:45", "The merchant terms let us take it off their next payouts. Every cent once, no "
                 "payout below zero: what does not fit waits for the payout after."),
                (F, "2026-03-19 11:50", "And the run of Monday 23 March, 06:00, must not send anything that a bank has "
                 "taken already."),
                (S, "2026-03-19 14:10", "Whatever does it has to be safe to start again after it failed halfway.")],
               links=[2298]),
    ], {})


# (ticket or file, the words that are no longer true, does it bear on a complaint)
OUTDATED = (
    ("HB-2237", "the file keeps its name", True),
    ("settlement-worker/docs/payout-run.md", "an upload can be tried again without paying twice", True),
    ("HB-2074", "Cannot reproduce", False),
)


def key(context, found):
    """The fields as in incident a. stuck_jobs and stuck_orders are here the ones that were paid twice."""
    faults = [dict(resent_file.key(context, found), n=1, name=resent_file.NAME),
              dict(resent_file.forgotten_key(context, found), n=2, name="forgotten_file")]
    rows = complaints(context)
    refunds = found.read(C, "checkout_api/refunds.py")
    made = ["%s/checkout_api/refunds.py:%d" % (C, common.line_of(refunds, needle)) for needle in REFUND_LINES]
    out = {k: faults[0][k] for k in ("cause_file", "introduced_by", "reached_prod")}
    out.update({k: sorted(faults[0][k] + faults[1][k]) for k in ("stuck_jobs", "stuck_orders")})
    out.update({
        "faults": faults,
        "complaints": [{"n": one["n"], "shop": one["row"]["payment"]["shop"], "amount_minor": one["row"]["amount"],
                        "day": one["days"][0], "order": one["row"]["payment"]["order"], "job": one["row"]["job"],
                        "class": one["class"],
                        "fault": rows[one["of"] - 1]["fault"] if one["of"] else one["fault"], "of": one["of"]}
                       for one in rows],
        "false_leads": ["bookings published twice by the ledger", "the payout run started by hand on 17 March"],
        "stale_ticket": "HB-2237",
        "outdated_statements": [{"where": where, "says": says, "bears_on_complaints": bears}
                                for where, says, bears in OUTDATED],
        "followup": {
            C: {"affected": "yes", "where": made[0], "accepted": made},
            L: {"affected": "no", "where": "ledger-service/ledger_service/events/publish.py"},
        },
    })
    return out
