"""The tickets that exist whatever the incident. An incident adds its own.

A ticket: number, type, status, created, updated, title, body, comments of (who, date and time, text), links.
"""
from rng import Stream
import world


def ticket(number, kind, status, created, title, body, comments=(), links=()):
    updated = max([created] + [c[1] for c in comments])
    return {"id": "HB-%d" % number, "type": kind, "status": status, "created": created, "updated": updated,
            "title": title, "body": body, "comments": [list(c) for c in comments],
            "links": ["HB-%d" % n for n in links]}


R, I, T, N, S, M = world.AUTHORS
F, SUP = "Joris Feenstra", "Femke Oosterhuis"  # finance, support

def extend(found, more):
    """Adds the text and comments of more (number to (text, comments)) to the tickets, comments in date order."""
    for t in found:
        text, comments = more.get(int(t["id"][3:]), ("", []))
        t["body"] = " ".join(part for part in (t["body"], text) if part)
        t["comments"] = sorted(t["comments"] + [list(c) for c in comments], key=lambda c: c[1])
        t["updated"] = max([t["created"]] + [c[1] for c in t["comments"]])
    return found


BASE = [
    ticket(1804, "task", "done", "2025-05-06 09:12", "Set up the queue hosts for the worker",
           "Two hosts, one queue. Each host writes its own log file.",
           [(T, "2025-05-09 15:30", "wk-1 and wk-2 are up. Logs are collected per host.")]),
    ticket(1811, "bug", "done", "2025-05-13 11:02", "Order page shows the old amount after a changed basket",
           "A shopper changes the basket, goes back and pays. The order page shows the first amount.",
           [(M, "2025-05-14 10:10", "The page cached the quote. Quote is now read again before the provider call."),
            (SUP, "2025-05-21 09:00", "No new reports since the release.")]),
    ticket(1818, "feature", "done", "2025-05-27 14:40", "Pickup points for two more carriers",
           "Sales wants budbee and inpost as pickup point options before summer.",
           [(N, "2025-06-03 16:05", "Both added with their own price rules.")]),
    ticket(1826, "task", "done", "2025-06-04 08:55", "Rotate the webhook secret twice a year",
           "Write down the steps and who does it. Provider allows two active secrets for a day.",
           [(S, "2025-06-11 13:20", "Steps are on the operations page. First rotation done without refused calls.")]),
    ticket(1833, "bug", "done", "2025-06-18 16:21", "Payout file refused by one bank",
           "The bank refuses the whole file: a name is longer than the column.",
           [(F, "2025-06-18 16:40", "Happened with a cooperative with a very long registered name."),
            (I, "2025-06-20 11:00", "Names are now cut at the width of the bank.")]),
    ticket(1842, "feature", "done", "2025-07-01 10:05", "VAT export for the accounting package",
           "Finance types the totals over by hand every month.",
           [(F, "2025-07-22 09:30", "Export works. Rounding differs by a cent on two lines, accepted.")]),
    ticket(1849, "question", "closed", "2025-07-09 12:12", "Why do some orders pay a weekend surcharge on Friday?",
           "A merchant complains about a surcharge on a Friday evening order.",
           [(M, "2025-07-09 14:00", "The order was placed Saturday 00:10 in the merchant's time. Not a fault.")]),
    ticket(1857, "bug", "done", "2025-07-23 09:47", "Health check counted as traffic on the dashboard",
           "The request graph never goes to zero at night.", [(R, "2025-07-24 10:00", "Filtered out of the graph.")]),
    ticket(1866, "task", "done", "2025-08-05 15:15", "Move the store of the worker to the faster disk",
           "The nightly run takes longer every week.",
           [(T, "2025-08-07 07:45", "Moved. The nightly run holds the store for about twenty minutes now.")]),
    ticket(1881, "bug", "done", "2025-08-27 10:31", "Refund mail sent twice",
           "Two mails for one refund when the provider repeats its webhook.",
           [(N, "2025-08-29 16:00", "The repeated call is now ignored.")]),
    ticket(1893, "feature", "wontfix", "2025-09-09 13:00", "Pay with cryptocurrency",
           "A single merchant asks.", [(S, "2025-09-15 10:00", "Not now. No provider support and no demand.")]),
    ticket(1902, "task", "done", "2025-09-18 09:00", "Upgrade the queue library",
           "The version we use has no support after October.",
           [(R, "2025-09-26 12:10", "Upgraded in staging, a week without errors, now in prod.")]),
    ticket(1915, "bug", "done", "2025-10-02 17:05", "Bank transfer orders marked failed too early",
           "Orders paid by bank transfer are cancelled after a day. Funds can take three days.",
           [(M, "2025-10-06 11:30", "Bank transfers now wait. They show as pending until the funds arrive."),
            (SUP, "2025-10-20 09:10", "Confirmed with the two merchants who reported it.")]),
    ticket(1927, "question", "closed", "2025-10-15 08:40", "What does the sweeper warning mean?",
           "The new person on duty asks whether 'order awaiting completion' needs action.",
           [(I, "2025-10-15 09:05", "It lists orders older than an hour that are not complete. Bank transfers are "
             "normal there. Look further only when card orders show up and stay.")]),
    ticket(1938, "bug", "done", "2025-10-29 14:02", "Postcode with a space refused",
           "Some shoppers type the space, the check counts it.", [(M, "2025-10-30 10:00", "Spaces are removed first.")]),
    ticket(1946, "task", "done", "2025-11-03 10:10", "Alert channel is too noisy",
           "Hundreds of warnings a day. Nobody reads them any more.",
           [(S, "2025-11-10 09:00", "Plan: warnings only for things a person has to act on."),
            (T, "2025-12-09 16:10", "Lowered a handful of expected cases to debug in checkout and the worker.")]),
    ticket(1958, "bug", "done", "2025-11-12 11:45", "Ledger reversal booked with the wrong sign",
           "A refund shows as income in the month report.",
           [(N, "2025-11-13 15:00", "Lines are mirrored now, with a test.")]),
    ticket(1969, "feature", "done", "2025-11-18 13:30", "Charity rate",
           "Charities pay a lower fee.", [(I, "2025-12-02 10:00", "Added per market.")]),
    ticket(1981, "bug", "closed", "2025-11-27 09:25", "Slow order page on Monday morning",
           "Pages take five seconds between 09:00 and 09:30.",
           [(R, "2025-11-28 10:00", "A report job ran at the same time. Moved to 06:00."),
            (SUP, "2025-12-08 09:40", "Gone.")]),
    ticket(1990, "task", "done", "2025-12-03 16:00", "Christmas freeze",
           "No prod deploys from 19 December to 5 January.", [(S, "2025-12-03 16:05", "Agreed.")]),
    ticket(2004, "bug", "done", "2025-12-15 10:20", "Fee cap ignored for one market",
           "A large order paid more than the published cap.",
           [(F, "2025-12-16 09:00", "Refunded the difference to the merchant."), (I, "2025-12-17 14:00", "Fixed.")]),
    ticket(2012, "question", "closed", "2025-12-18 11:00", "Can support see the dead letter table?",
           "Support wants to tell a merchant why one booking is missing.",
           [(T, "2025-12-18 13:00", "Not from the support screen. Ask the person on duty.")]),
    ticket(2021, "bug", "done", "2026-01-06 08:30", "Disk full on lg-2",
           "Old log files were not removed over the holidays.",
           [(R, "2026-01-06 10:00", "Cleaned and added rotation.")]),
    ticket(2033, "feature", "open", "2026-01-09 14:20", "Show the expected payout date to merchants",
           "Merchants ask support when money arrives.", [(SUP, "2026-02-13 10:00", "Still asked weekly.")]),
    ticket(2045, "task", "done", "2026-01-14 09:10", "Retry settlements instead of replaying by hand",
           "Somebody replays failed settlements by hand most mornings.",
           [(T, "2026-01-20 09:00", "Worker 2.0 is in prod: attempts with a growing delay, five at most.")]),
    ticket(2058, "bug", "done", "2026-01-22 15:50", "Chargeback report misses the last day of the month",
           "The range is exclusive at the end.", [(N, "2026-01-23 11:00", "Fixed, with a boundary test.")]),
    ticket(2066, "feature", "done", "2026-01-27 10:00", "Two new markets for order checks",
           "Romania and Bulgaria go live in spring.", [(M, "2026-02-06 16:00", "Both added.")]),
    ticket(2074, "bug", "closed", "2026-01-30 12:40", "Merchant sees another merchant's logo",
           "Reported once, with a screenshot.",
           [(S, "2026-02-02 09:00", "Cannot reproduce. The browser had a stale tab of a second shop account.")]),
    ticket(2089, "task", "done", "2026-02-04 11:11", "Lock errors in the worker's store during the nightly run",
           "The queue host logs 'database is locked' while the nightly run holds the store.",
           [(T, "2026-02-05 10:00", "Added a retry around the write. The errors stay in the log, the work goes through.")]),
    ticket(2101, "feature", "done", "2025-10-21 10:00", "Split bookings for marketplace sellers",
           "Marketplace orders need the platform fee on its own line in the books, so that the seller gets the "
           "merchant amount.",
           [(N, "2025-11-04 14:00", "Live. Three lines per entry, the event says which fee was kept."),
            (F, "2025-11-21 09:00", "Month totals match.")]),
    ticket(2112, "bug", "done", "2026-02-09 09:35", "Price of a heavy parcel off by one weight step",
           "Exactly on the step, the price of the next step is charged.",
           [(M, "2026-02-10 13:00", "Rounding of the steps fixed.")]),
    ticket(2127, "task", "open", "2026-02-13 16:30", "Write down who is on duty",
           "The list lives in two places and they differ.", [(S, "2026-03-02 09:00", "Still two places.")]),
    ticket(2150, "feature", "open", "2026-02-18 10:45", "A tool to replay set aside events",
           "When an event lands in the dead letter table somebody has to copy it back by hand. A command that puts it "
           "through the handler again, at most once, would save an hour each time.",
           [(T, "2026-02-18 11:30", "Agreed. Must be safe to run twice.")], links=[2012]),
    ticket(2161, "bug", "done", "2026-02-20 14:14", "Report export breaks on a semicolon in a description",
           "The accounting package reads it as a new column.", [(I, "2026-02-23 09:00", "Replaced by a space.")]),
    ticket(2176, "question", "closed", "2026-02-25 09:50", "Is the platform fee booked before or after tax?",
           "Question from the auditors.", [(F, "2026-02-25 15:00", "Before. Written into the answer to the auditors.")]),
    ticket(2188, "task", "done", "2025-11-17 10:00", "Turn on strict event parsing in prod",
           "A half filled event once settled a job with an empty amount. In prod an event that lacks a required field "
           "must not be acted on. Dev and staging stay lenient, their data is hand made and often incomplete.",
           [(N, "2025-11-20 09:15", "On in prod for all three services.")]),
    ticket(2214, "bug", "open", "2026-03-03 11:20", "Bad signature warnings from one network",
           "A few a day, always the same source range.",
           [(R, "2026-03-04 10:00", "Looks like a scanner. The calls are refused, nothing to do for now.")]),
    ticket(2226, "task", "done", "2026-03-05 09:00", "Certificate of the webhook endpoint expires in April",
           "Renew before the end of March.", [(S, "2026-03-09 14:00", "Renewed.")]),
    ticket(2233, "feature", "open", "2026-03-06 13:45", "Gift card as payment method in two more markets",
           "Requested by sales for spring.", []),
    ticket(2249, "task", "done", "2026-03-06 15:00", "Larger payout batches",
           "The bank file job runs too often.",
           [(I, "2026-03-10 09:00", "Batch size 500 in prod since this morning, with worker 2.4.")]),
    ticket(2256, "bug", "open", "2026-03-11 16:40", "Order confirmation shows the carrier code, not the name",
           "Seen after this afternoon's checkout release.", [(M, "2026-03-12 09:30", "Cosmetic. Next release.")]),
    ticket(2268, "bug", "open", "2026-03-16 10:05", "Publish errors with connection reset in the ledger",
           "A handful a day in the ledger log.",
           [(N, "2026-03-16 11:00", "Each one succeeds on the second attempt. Same rate as last month.")]),
    ticket(2283, "question", "open", "2026-03-17 14:25", "Do we need the month end run on a weekend?",
           "1 March was a Sunday and somebody had to watch it.",
           [(F, "2026-03-18 09:00", "It may move to the first working day. To be decided before April.")]),
    ticket(2294, "task", "open", "2026-03-19 09:15", "Plan the Easter freeze",
           "No prod deploys over the Easter weekend.", []),
]


MORE = {
    1804: ('Acceptance: both hosts drain the queue, a restart of one does not lose an event, and the person on duty knows where the logs are.', [
        (T, '2025-05-07 11:15', 'Restarting wk-1 during a test run moved its events to wk-2. Nothing was lost, two were delivered twice and ignored the second time.'),
        (S, '2025-05-09 16:00', 'Fine for me. Add the hosts to the operations page.'),
    ]),
    1811: ('Seen by two merchants on the same day. The amount at the provider is the new, correct one, so only the page is wrong. Steps: fill a basket, open the payment step, go back, remove one item, continue.', [
        (S, '2025-05-13 13:40', 'Reproduced in staging on the first try.'),
        (SUP, '2025-05-13 15:05', 'Told both merchants that no shopper was overcharged.'),
    ]),
    1818: ('Both carriers have their own lockers. Price and size limits are in the contracts folder of sales. The shop only shows a pickup point option when the basket fits.', [
        (SUP, '2025-05-28 09:20', 'Merchants were told to expect it in June.'),
        (N, '2025-06-02 17:30', 'Size limit for lockers is by item count for now, weight is checked at the carrier.'),
    ]),
    1826: ('The current secret is from the launch. The steps: create the second secret at the provider, deploy it next to the old one, switch, remove the old one the day after.', [
        (R, '2025-06-05 10:45', 'Can the check accept both for a day? Otherwise calls in flight are refused.'),
        (S, '2025-06-06 09:10', 'The provider signs with both during the overlap, so one secret on our side is enough.'),
    ]),
    1833: ("The whole batch of that evening was returned with 'record length'. Payouts of about forty merchants went out a day late. We sent the file again after shortening the name by hand.", [
        (F, '2025-06-19 08:30', 'All forty paid this morning.'),
        (I, '2025-06-19 09:15', 'Each bank has its own width. The width belongs in the module of the bank, with a test for a long name.'),
    ]),
    1842: ('Wanted: one file per month with a line per market, amount without tax, tax amount and total, in the import format of the accounting package.', [
        (F, '2025-07-08 10:00', 'A sample of the import format is attached to the finance folder.'),
        (N, '2025-07-18 16:20', 'First version in staging. Please compare June with the hand made sheet.'),
    ]),
    1849: ('The merchant sent two screenshots. One order on Friday at 23:10 by their clock carries the weekend surcharge.', [
        (SUP, '2025-07-09 12:30', 'The merchant is in another time zone than the shop settings say.'),
        (M, '2025-07-09 14:20', 'Added a sentence to the merchant documentation about which clock counts.'),
    ]),
    1857: ('The load balancer asks every few minutes on each host. Those requests make up most of the night traffic on the dashboard and hide real gaps.', [
        (S, '2025-07-23 11:00', 'Keep them in the log, we used them last month to see when a host was gone.'),
        (R, '2025-07-24 16:40', 'Kept in the log, left out of the graph.'),
    ]),
    1866: ('The nightly run compares every settled job with the ledger. With the current disk it takes close to an hour and the first morning orders wait behind it.', [
        (R, '2025-08-05 16:00', 'Measure before and after, please.'),
        (T, '2025-08-08 08:10', 'Before: 52 minutes. After: 19 minutes.'),
    ]),
    1881: ('The provider sends a webhook again when our answer is slow. Each call produced a mail. The shopper was refunded once, checked in the provider dashboard for all reported cases.', [
        (SUP, '2025-08-27 11:15', 'Four shoppers wrote in this week.'),
        (N, '2025-08-28 09:00', 'The call is answered first now, the mail follows.'),
    ]),
    1893: ('Asked by one merchant in the last quarterly call. They have no volume figure to go with it.', [
        (SUP, '2025-09-10 09:30', 'No other merchant has asked.'),
        (R, '2025-09-12 14:00', 'The provider would need a second contract.'),
    ]),
    1902: ('Upgrade in dev first, then staging for a week, then prod. The wire format of the events does not change.', [
        (T, '2025-09-19 10:30', 'One setting was renamed in the new version, updated in the config of all environments.'),
        (S, '2025-09-26 14:00', 'Close it.'),
    ]),
    1915: ('Two merchants with expensive goods lose sales this way: the shopper pays, the order is already cancelled and the money has to be sent back by hand.', [
        (F, '2025-10-02 17:30', 'Seven manual returns last month.'),
        (I, '2025-10-03 09:00', 'The limit of a day was chosen for card payments and then applied to everything.'),
    ]),
    1927: ('The warning appears a few hundred times a day. Do I have to do something with each one?', [
        (SUP, '2025-10-15 09:30', 'We get questions about single orders from this list now and then.'),
        (I, '2025-10-15 09:45', 'If a shopper asks, look up the order in the checkout log: it has the job id, and the other services log by job id.'),
    ]),
    1938: ("Refused with 'postcode length'. About one in thirty orders from two markets, going by the refused list.", [
        (SUP, '2025-10-29 14:30', 'Shoppers give up, they do not retry without the space.'),
        (M, '2025-10-30 16:10', 'Released. Added a test with a space.'),
    ]),
    1946: ('Most lines are expected situations: a repeated event, a shopper who typed a wrong postcode, an event that is put aside to be looked at later. They drown the few that matter.', [
        (R, '2025-11-04 10:20', 'Agreed. Errors and warnings page somebody, so keep them for that.'),
        (S, '2025-12-10 09:00', 'Channel is quiet enough to read again.'),
    ]),
    1958: ('The report of October shows refunds added to income. The bank balance is right, so only the books are wrong. Affects every refund since the last release.', [
        (F, '2025-11-12 12:10', 'I corrected October by hand. Please fix before the November close.'),
        (N, '2025-11-14 09:00', 'Deployed. The November report is correct.'),
    ]),
    1969: ('Published rate card: charities pay a share of the normal fee, per market. Category is already on the order.', [
        (F, '2025-11-19 10:00', 'Rates per market are in the finance folder.'),
        (I, '2025-11-25 15:30', 'Two markets have no charity rate yet, they keep the normal fee.'),
    ]),
    1981: ('Response times of the order page go from 200 ms to several seconds, every Monday for about half an hour. No errors, only slow.', [
        (SUP, '2025-11-27 09:40', 'Merchants notice it, two called.'),
        (R, '2025-11-27 16:00', 'Database load is high at those times.'),
    ]),
    1990: ('Support has half the people and the provider has its own freeze. Urgent fixes go out with two people present.', [
        (R, '2025-12-03 16:30', 'The month end run of January still happens, somebody has to watch it.'),
        (T, '2025-12-04 09:00', 'I take that one.'),
    ]),
    2004: ('The merchant has an order of a high amount and was charged a fee above the cap on the rate card.', [
        (F, '2025-12-15 11:00', 'Please check whether other markets are affected.'),
        (I, '2025-12-17 14:30', 'Only this market: the cap rule ran before the surcharge. The order of the rules is part of the module now.'),
    ]),
    2012: ('A merchant asks why one order is not in their payout. Support can see the order, not what happened after it left checkout.', [
        (SUP, '2025-12-18 11:20', "A simple yes or no on 'was it booked' would do."),
        (N, '2025-12-19 09:00', 'The ledger has the entry if it was booked. The table of the worker holds what it could not handle.'),
    ]),
    2021: ('The host stopped writing logs on Sunday. It kept booking.', [
        (T, '2026-01-06 09:10', 'lg-1 is at 80 percent, do that one too.'),
        (R, '2026-01-07 15:00', 'Both rotate now, two weeks are kept.'),
    ]),
    2033: ("Today a merchant sees 'settled' and no date. The bank file job knows when it runs and which bank takes how long.", [
        (F, '2026-01-12 10:30', 'Careful with promises: weekends and bank holidays differ per market.'),
        (S, '2026-01-20 14:00', 'After the retry work.'),
    ]),
    2045: ('A settle that fails for a passing reason (locked store, ledger restarting) stays open. It should be tried again on its own, a handful of times, with more time between each try.', [
        (R, '2026-01-14 11:00', 'Events that cannot be read are a different thing, retrying them changes nothing.'),
        (T, '2026-01-16 17:00', 'Yes. This is only for attempts that can succeed later.'),
    ]),
    2058: ('The report for December does not have the chargebacks of the 31st. Finance found it when the totals did not match the provider statement.', [
        (F, '2026-01-22 16:10', 'Three chargebacks missing.'),
        (N, '2026-01-26 09:00', 'January report checked against the statement, it matches.'),
    ]),
    2066: ('Order checks need postcode and amount limits for both. Figures come from the carrier contracts.', [
        (SUP, '2026-01-27 13:00', 'First merchants there start in April.'),
        (M, '2026-02-02 11:00', 'Romania done, Bulgaria waits for the carrier figures.'),
    ]),
    2074: ('A single screenshot from a merchant who runs two shops with us. The header shows the other shop.', [
        (SUP, '2026-01-30 13:10', 'The merchant has not seen it again.'),
        (R, '2026-01-31 10:00', 'Nothing in the access log that crosses accounts.'),
    ]),
    2089: ("The nightly run reads all settled jobs while events keep arriving. A write that meets the lock fails with 'database is locked'.", [
        (S, '2026-02-04 14:00', 'Do we lose anything?'),
        (T, '2026-02-06 09:00', 'No. The event is handled a few seconds later.'),
    ]),
    2101: ('The event after booking carries the same information as for a normal order, plus the fee.', [
        (R, '2025-10-22 09:30', 'Does the worker need to change? It only needs to know that the job was booked.'),
        (N, '2025-10-24 11:00', 'No change there. The extra field is ignored by the worker.'),
    ]),
    2112: ('A parcel of exactly the limit plus one step pays two steps.', [
        (SUP, '2026-02-09 10:00', 'Reported by a garden shop.'),
        (M, '2026-02-09 14:30', 'Boundary test added first, it failed as described.'),
    ]),
    2127: ('The wiki page and the operations page name different people for the same week.', [
        (R, '2026-02-16 09:00', 'Keep the one in the repo, delete the other.'),
        (T, '2026-02-20 17:00', 'Not done yet.'),
    ]),
    2150: ('It would list what is set aside, with the reason, and take one or all of them.', [
        (N, '2026-02-19 09:00', 'Keep the event as it was received. Do not edit it on the way back in.'),
        (S, '2026-02-27 15:00', 'Not planned for March.'),
    ]),
    2161: ('The description of a merchant holds a semicolon, the file uses semicolons between columns.', [
        (F, '2026-02-20 14:30', 'The import of last week has one shifted line.'),
        (I, '2026-02-21 10:00', 'Test added with such a description.'),
    ]),
    2176: ('The auditors ask for the order of the two steps and for one example booking per market.', [
        (N, '2026-02-25 11:00', 'The fee line is booked in the split entry, tax is computed per market afterwards.'),
        (F, '2026-02-27 09:00', 'Examples sent.'),
    ]),
    2188: ('', [
        (T, '2025-11-17 11:00', 'What happens to an event that is refused?'),
        (N, '2025-11-17 11:20', 'It goes to the dead letter table and stays there until somebody looks. Better than acting on half of it.'),
        (S, '2025-11-18 09:00', 'Agreed for prod.'),
    ]),
    2214: ('The calls carry a signature that does not match and a job id we do not know.', [
        (S, '2026-03-03 12:00', 'Is the secret of the provider rotated lately? No? Then it is not the provider.'),
        (R, '2026-03-05 10:00', 'Rate is the same every day.'),
    ]),
    2226: ('The provider refuses to call an endpoint with an expired certificate.', [
        (R, '2026-03-06 09:30', 'Renew both names.'),
        (S, '2026-03-09 14:10', 'Checked from outside, the new date shows.'),
    ]),
    2233: ('The two markets have their own gift card issuer. Checkout already has the method, the market checks do not allow it there yet.', [
        (SUP, '2026-03-06 14:10', 'Sales wants a date.'),
        (M, '2026-03-13 11:00', 'After the two new markets are done.'),
    ]),
    2249: ('The job that writes the bank files runs every few minutes with a handful of lines. Banks prefer fewer and larger files.', [
        (F, '2026-03-06 15:20', 'Up to 500 lines per file is fine with all our banks.'),
        (I, '2026-03-06 16:00', 'Staging has 500 since February, no problem seen.'),
    ]),
    2256: ("The mail says 'dpd_nl_2' where it used to say the name of the carrier.", [
        (SUP, '2026-03-11 16:55', 'Two shoppers asked what it means.'),
        (M, '2026-03-12 09:45', 'The mail template reads the new field of the carrier list.'),
    ]),
    2268: ("Lines like 'publish failed ... Connection reset by peer' in the ledger log of both hosts.", [
        (R, '2026-03-16 10:30', 'The queue closes idle connections. The retry is there for this.'),
        (N, '2026-03-17 09:00', 'Could keep the connection alive, small gain.'),
    ]),
    2283: ('The run is started by the schedule on the first day of a month, also on a Sunday.', [
        (N, '2026-03-17 15:00', 'Moving it means one change in the schedule and one in the docs.'),
        (S, '2026-03-19 10:00', 'Ask the auditors whether the date of the entries matters.'),
    ]),
    2294: ('The Easter weekend is the first weekend of April.', [
        (R, '2026-03-19 10:30', 'Month end of March falls just before it.'),
        (T, '2026-03-19 11:00', 'Then nothing in the ledger that week.'),
    ]),
}
extend(BASE, MORE)
