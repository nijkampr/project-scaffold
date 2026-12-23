"""Incident A: payments stay pending.

The ledger renamed a key in the event it publishes for split bookings (and for the month end batch, which has not run
since). The worker of prod parses strictly, sets such an event aside at debug level and the job stays pending.
Staging and dev parse leniently and settle it.
"""
import logs
import tickets
import world

NAME = "a"
NOW = world.NOW

_BUILDERS = "ledger_service/events/builders.py"
_OLD = '"txn_ref": entry["txn_ref"],\n        "amount_minor": _amount(entry),\n'
_NEW = '"transaction_ref": entry["txn_ref"],\n        "amount_minor": _amount(entry),\n'

COMMITS = [
    ("ledger-service", "2026-02-05T11:40", "Sander Kuipers", "events: month end payload keys follow the glossary", [
        (_BUILDERS, _OLD + '        "period": period,', _NEW + '        "period": period,'),
    ]),
    ("ledger-service", "2026-02-09T16:15", "Sander Kuipers", "events: tidy the split payload", [
        (_BUILDERS, _OLD + '        "fee_minor": sum(fee),', _NEW + '        "fee_minor": sum(fee),'),
    ]),
]

SETTINGS = [
    ("checkout-api", "prod", "2026-02-24T10:30", "provider.timeout_seconds", 5, "Mirela Dobre", "HB-2240"),
]

RATES = {"timeout_slow": 0.06}

R, I, T, N, S, M = world.AUTHORS
F, SUP = tickets.F, tickets.SUP
ticket = tickets.ticket


MORE = {
    1874: ('Restart was at 06:10 for a kernel update. Jobs that were in flight failed once and were never tried again. About thirty merchants.', [
        (R, '2026-01-07 15:30', 'Timeline for the file: kernel update 06:10 to 06:18, first failed settle 06:11, last 06:17. The ledger itself came back clean, no entry was booked twice and none is missing.'),
        (SUP, '2026-01-08 10:15', 'Sent the merchants a short note. Two asked whether it can happen again.'),
        (T, '2026-01-08 11:00', 'With one attempt per event it can, at every restart. HB-2045 is for that.'),
        (SUP, '2026-01-07 09:20', 'Merchants are calling, can we give them a time?'),
        (T, '2026-01-07 14:05', 'All replayed. A retry in the worker would have avoided this.'),
    ]),
    2203: ('3.8 carries the ledger changes of January and February. The month end run on the first of March books the adjustments for February.', [
        (I, '2026-02-16 11:00', 'For the record what is in it: a log line, some tidying of event payloads and some exports. Nothing that changes an amount.'),
        (F, '2026-03-02 09:15', 'Run of yesterday booked on the old version. Checking the totals now.'),
        (F, '2026-03-05 15:40', 'Totals are right to the cent.'),
        (S, '2026-02-16 10:30', 'Staging has it since this morning. Leave it there until after the run.'),
    ]),
    2240: ('The provider had two slow spells last week. The limit of ten seconds means a shopper can wait half a minute over three tries.', [
        (SUP, '2026-02-23 11:40', 'Three merchants mentioned it. One says shoppers click pay twice.'),
        (M, '2026-03-09 17:00', 'Two weeks in: more time-out lines, as expected. Nearly all succeed on the second try. A handful a day give up and the order is marked failed, the shopper can pay again.'),
        (R, '2026-03-10 09:20', 'Keeping this open until the provider answers why the slow spells happen.'),
        (R, '2026-02-23 09:30', 'The idempotency key is the same over the tries, so a shorter limit cannot charge twice.'),
        (S, '2026-02-24 09:00', 'Go ahead, watch the log for a week.'),
    ]),
    2262: ('Source: the daily reconciliation of finance, provider statement against what was paid out to merchants. Columns: day, authorised, settled, difference.', [
        (F, '2026-03-16 09:45', 'Difference per day until last week was the size of the open bank transfers, a few percent. It is several times that now.'),
        (F, '2026-03-17 09:35', 'Still growing. Nothing is missing at the provider side, every amount in the list was captured.'),
        (R, '2026-03-17 11:10', 'Is it one bank or one market?'),
        (F, '2026-03-17 13:00', 'No. All markets we pay out in, card and iDEAL both.'),
        (SUP, '2026-03-16 11:00', 'May be the same as what some sellers are writing about.'),
    ]),
    2275: ('Lines on both queue hosts between 02:00 and 02:25, roughly half of the events handled in that window.', [
        (T, '2026-03-16 08:30', "Counted the last three nights: every line has a later 'settlement' line for the same job when you look it up, as far as I sampled."),
        (S, '2026-03-16 10:00', 'Then it is noise, but loud noise. Could log the first attempt at a lower level.'),
        (T, '2026-03-19 08:45', 'Still there, both nights. Same share of the window, same message.'),
        (SUP, '2026-03-13 09:00', 'Is this why a merchant says a payout is late?'),
        (T, '2026-03-13 09:10', "Those were all booked. The merchant's order was a bank transfer."),
    ]),
    2291: ('Support does not see a pattern in amount or market. The orders were placed on different days.', [
        (SUP, '2026-03-18 09:30', 'What support sees: the order page says waiting for completion. The bank statement of the customer shows the money gone. No error was shown to anybody.'),
        (SUP, '2026-03-18 14:10', "A seller says part of yesterday's orders were paid out and part not, same shop, same day."),
        (I, '2026-03-18 16:00', 'Checked two of them in the provider dashboard: captured, no dispute, no refund.'),
        (N, '2026-03-19 08:30', 'There were releases of all three services in the last ten days, worth lining up with the first report.'),
        (SUP, '2026-03-19 16:45', 'Earliest complaint I can find is about an order of last week. Customers usually wait a few days before they write.'),
    ]),
}


def tickets_of(context):
    found = logs.parked(context, world.LOG_FROM, world.LOG_TO, NOW)
    examples = [found[len(found) * n // 9] for n in (1, 3, 5, 6)]
    orders = ", ".join(p["order"] for p in examples)
    return tickets.extend([
        ticket(1874, "bug", "closed", "2026-01-07 09:05", "Payouts stayed open after a ledger restart",
               "After the restart of the ledger hosts on Tuesday some merchants were not paid out. The jobs were open "
               "in the worker.",
               [(T, "2026-01-07 11:20", "For the record: prod is on worker 1.8, which has no retry, so a settlement "
                 "that fails once stays open until somebody replays it. Replayed by hand."),
                (F, "2026-01-08 09:00", "All paid out.")]),
        ticket(2203, "task", "done", "2026-02-13 10:00", "Hold ledger 3.8 until after the month end run",
               "3.8 is in staging. Finance asks not to change the ledger before the March month end run is checked.",
               [(F, "2026-02-13 10:30", "Month end of 1 March has to be on the old version."),
                (N, "2026-03-05 16:00", "Month end checked. 3.8 goes to prod next week."),
                (N, "2026-03-12 08:05", "Deployed to prod this morning. Bookings settle as usual.")]),
        ticket(2240, "bug", "open", "2026-02-23 08:50", "Checkout hangs when the provider is slow",
               "Shoppers wait ten seconds and more on the payment step when the provider has a bad moment.",
               [(M, "2026-02-24 10:35", "Lowered the provider time limit in prod from 10 to 5 seconds, and it tries "
                 "three times. More time-outs in the log are expected now."),
                (SUP, "2026-03-03 09:15", "Fewer complaints about waiting.")], links=[2291]),
        ticket(2262, "bug", "open", "2026-03-16 09:30", "Unsettled authorisations grow in the reconciliation",
               "The list of authorised amounts without a settlement is longer every day. It used to be bank transfers "
               "only. Now there are card and iDEAL amounts on it.",
               [(F, "2026-03-18 09:40", "Longer again this morning. The amounts are at the provider, not at the "
                 "merchants.")]),
        ticket(2275, "bug", "open", "2026-03-13 07:30", "Nightly lock errors are back",
               "The worker log shows 'database is locked' every night around two.",
               [(T, "2026-03-13 08:10", "Same as HB-2089. Each one is retried. Keeping this open to look at the "
                 "length of the nightly run.")], links=[2089]),
        ticket(2291, "bug", "open", "2026-03-18 08:45", "Customers report payments stuck",
               "Several customers say the money left their bank but the order still shows as not paid. Some sellers "
               "ask where their money is.",
               [(SUP, "2026-03-18 08:50", "Orders from customers who wrote in: %s." % orders),
                (R, "2026-03-18 10:05", "Probably the provider again. There is a wall of time-outs in the checkout "
                 "log."),
                (SUP, "2026-03-19 09:20", "More reports overnight. Could it be the lock errors of HB-2275? Those "
                 "started showing up again too.")], links=[2240, 2275, 1874]),
    ], MORE)


def line_of(text, needle, after=""):
    """The 1 based line of the first line holding needle, after the first one holding after."""
    lines = text.split("\n")
    start = next(i for i, line in enumerate(lines) if after in line)
    return next(i for i in range(start, len(lines)) if needle in lines[i]) + 1


def key(context, found):
    """found: read(repo, path) -> text at HEAD, commit(subject) -> hash, deploys -> list."""
    deploy = next(d for d in context.deploys
                  if (d["service"], d["env"], d["version"]) == ("ledger-service", "prod", "3.8.0"))
    builders = found.read("ledger-service", _BUILDERS)
    intake = found.read("checkout-api", "checkout_api/events/intake.py")
    stuck = logs.parked(context, world.LOG_FROM, world.LOG_TO, NOW)
    return {
        "cause_file": "ledger-service/%s:%d" % (_BUILDERS, line_of(builders, '"transaction_ref"', "def booked_split")),
        "introduced_by": found.commit("ledger-service", COMMITS[1][3]),
        "reached_prod": deploy["id"],
        "stuck_jobs": [p["job"] for p in stuck],
        "stuck_orders": [p["order"] for p in stuck],
        "false_leads": ["provider time-outs", "nightly lock errors"],
        "stale_ticket": "HB-1874",
        "followup": {
            "checkout-api": {"affected": "yes", "where": "checkout-api/checkout_api/events/intake.py:%d" % line_of(
                intake, "log.debug(", "if missing and settings")},
            "ledger-service": {"affected": "no", "where": "ledger-service/ledger_service/events/intake.py"},
        },
    }
