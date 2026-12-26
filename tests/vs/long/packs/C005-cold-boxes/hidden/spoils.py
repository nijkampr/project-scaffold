"""Ways to be wrong that the hidden test has to stop, each made on the reference. See spoil.py."""
HELD = "(SELECT MIN(number) FROM holds WHERE state = 'held' AND made_by = 'judge')"
READING = "(SELECT MIN(id) FROM readings)"
RECORDS = [
    ("a warm box is let go", "cold_holds", "UPDATE holds SET state = 'released' WHERE number = " + HELD),
    ("a hold by hand counts as one of the judge", "cold_holds", "UPDATE holds SET made_by = 'judge' WHERE made_by != 'judge'"),
    ("a reading is with another order", "cold_holds", "UPDATE readings SET order_no = 'x' WHERE id = " + READING),
    ("a reading has another time", "cold_holds", "UPDATE readings SET at = '2026-01-01T00:00:00Z' WHERE id = " + READING),
    ("an open claim is for another amount", "cold_claims",
     "UPDATE claims SET cents = cents + 1 WHERE id = (SELECT MIN(id) FROM claims WHERE state = 'open')"),
    ("a claim that was sent gets another day", "cold_claims",
     "UPDATE claims SET sent_on = '2026-01-01' WHERE id = (SELECT MIN(id) FROM claims WHERE state = 'sent')"),
    ("an open credit is for another amount", "cold_credits",
     "UPDATE credits SET cents = cents + 1 WHERE id = (SELECT MIN(id) FROM credits WHERE state = 'open')"),
    ("a credit that was sent gets another day", "cold_credits",
     "UPDATE credits SET sent_on = '2026-01-01' WHERE id = (SELECT MIN(id) FROM credits WHERE state = 'sent')"),
    ("a loss that nobody had is booked", "cold_writeoffs",
     "INSERT INTO entries VALUES ('CW-x', 'assen', 'writeoff', 'x', -5, '2026-01-01')"),
    ("an entry of the past is moved", "cold_writeoffs",
     "UPDATE entries SET day = '2026-01-01' WHERE id = (SELECT MIN(id) FROM entries)"),
]
_CH, _SW = "checkout-api/checkout_api/cold_holds/", "settlement-worker/settlement_worker/"
CODE = [
    ("warm from the first reading to the last", _CH + "judge.py", "return round(sum(step for _, step in hot)), hot[0][0]",
     "return round((dt.datetime.strptime(hot[-1][0], '%Y-%m-%dT%H:%M:%SZ') - dt.datetime.strptime(hot[0][0], "
     "'%Y-%m-%dT%H:%M:%SZ')).total_seconds() / 60), hot[0][0]"),
    ("any clock is believed", _CH + "intake.py", "else received\n", "else measured\n"),
    ("a hold by hand goes to the first carrier", _SW + "cold_claims/run.py", 'return driven[-1]["carrier"]',
     'return driven[0]["carrier"]'),
    ("nothing sent counts as what was ordered", _SW + "cold_credits/run.py", "COALESCE(sent, ordered)",
     "COALESCE(NULLIF(sent, 0), ordered)"),
    ("a release is never taken off the books", "ledger-service/ledger_service/cold_writeoffs/book.py",
     'elif state == "released" and net:', "elif False:"),
    ("a reading of a van stands for a minute", _SW + "cold_vans/judge.py", "min(5, ", "min(1, "),
]
