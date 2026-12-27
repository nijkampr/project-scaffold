# Money back for stand-ins

A stand-in that the customer did not want goes back with the driver, and he gets back what he was debited for it.

- `refusals` is the copy of the scans at the door, `debited` what each pick was debited, `by_hand` what support gave from the
  till.
- The driver app sends a reason with a scan. `refused`: he did not want it. `damaged`: it was broken, the claims desk settles
  that and nothing is paid here.
- At 23:30 the run makes a credit for each scan that should have money and has none. For some of the packs it is that part of
  what was debited, rounded down.
- A pick in `by_hand` was paid from the till, in full. It is settled and gets no credit.
- On Monday and Wednesday at 06:30 the open credits go to the bank.

## Putting a credit right

- A credit that is `open` is changed in place. One that went to the bank never changes.
- `sent` and `sent_on` say that a credit was in a transfer, and on which day. One that says so and was in none has not gone:
  it is `open` again, with no `sent_on`, and the next transfer takes it.
- A credit that is missing is made like the run makes it.
- A credit is above zero, and a scan has one.

## Running it

    python3 -m settlement_worker.standin_credits --store standin_credits.db run --day 2026-01-31
    python3 -m settlement_worker.standin_credits --store standin_credits.db send --day 2026-01-31

A credit carries the number of the scan it is for, the pick and the day it was made. A scan of a pick that was never debited
waits: it is in `refusals`, and the run takes it up once `debited` has the pick. Support sees in `by_hand` who gave what from
the till and when.
