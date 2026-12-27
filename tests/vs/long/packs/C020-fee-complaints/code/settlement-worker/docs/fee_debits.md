# Debits for deliveries

The price of a delivery is taken off the customer's account after it has been made.

- `closed` is what the checkout sends each night: what an order costs (`docs/fee_close.md` there). 0 costs nothing.
- `deliveries` is what the vans report, a line for each van that reaches the door.
- At 01:00 the run makes a charge for the deliveries of the days before.
- On Monday and Thursday at 06:00 the open charges are taken off the accounts.
- An order is paid for once, whatever it takes to bring it.

## Putting a charge right

- A charge that is `open` and should not be there is `dropped`, in place.
- One that was `collected` is on the statement of the customer's bank, so its row never changes. He gets the money back with
  a row in `credits`, which goes out the same day. Support does the same from its screen, with its name in `who`. Nobody
  gets the same money back twice.
- The books of ledger-service hear of every charge and credit by themselves, over the night (`docs/fee_books.md` there).

## What comes in

The phones of the drivers send a line when a van reaches the door. A phone that has no connection sends the same line
again later, so a delivery is kept once under its own id.

The charge runs at 01:00 and takes what is there at that moment.

## Looking something up

The log of `fee-debits` has a line for every report that came in, every charge that was made, every debit and every credit
from the screen. A row of `charges` shows its state now; what it was on a given day follows from `day` and `collected_on`.
