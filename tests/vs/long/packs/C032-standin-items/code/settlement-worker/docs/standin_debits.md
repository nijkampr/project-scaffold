# What a stand-in costs

A customer pays for a stand-in after the delivery, by direct debit. The promise: never more than he paid for what it stands
in for.

- `lines` is the copy of the picks of the checkout (`docs/standin_picks.md` there), `deliveries` which orders were delivered
  and when.
- At 22:00 the run makes a debit for each line of a delivered order that is in the tote (`state` `in`), was allowed (`ok`) and
  has none. It is what the stand-in is worth, `sub_qty` times `sub_cents`, and never more than the price of the packs it stands
  in for at the checkout, `short` times `cents_each`.
- What the customer hands back at the door is debited all the same. It comes back as a credit (`docs/standin_credits.md`).
- On Monday and Wednesday at 06:00 the open debits go to the bank.

## Putting a debit right

- A debit that is `open` is changed in place. One that should not be there gets the state `dropped`.
- One that was `sent` is on the customer's bank statement, so its row never changes. What was too much goes back as a row in
  `paybacks` for that debit. What was too little we do not ask for.
- A debit is above zero, and a line has one.

## Running it

    python3 -m settlement_worker.standin_debits --store standin_debits.db run --day 2026-01-31
    python3 -m settlement_worker.standin_debits --store standin_debits.db send --day 2026-01-31

A debit carries the number of the pick and of the order, what it takes and the day it was made. `send` marks everything that
is open as sent, in one transfer file for the bank, and writes the day in `sent_on`. A second `run` on the same day finds
nothing new. The bank takes about two working days to book a debit on the customer's account.
