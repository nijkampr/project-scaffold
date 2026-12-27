# Savings stamps: money for a card

A customer can have a full card paid out on his bank account, at 5.50 (`card_cents`).

- A request is a row in `requests`. At 01:30 the run takes the open requests of the days before: a card with 50 stamps gets a
  payment, any other is refused.
- A card pays out once: as a discount on an order or as money.
- `used` has the cards that went on an order, from the checkout. `back` is set when that order was cancelled and the card is the
  customer's again.
- On Tuesday and Friday at 06:00 the open payments go to the bank.
- `cards` is the copy of the full cards that the checkout sends.

## Putting a payment right

- A payment that is `open` and should not have been made becomes `withdrawn`, and its request too.
- One that was `sent` is on the customer's account, so its row stays. It is taken back with the direct debit of Thursday: a row
  in `recoveries` for it. One that has a row is settled, also when the desk made it.
- The shop paid for every payment: when one is withdrawn or taken back, its account gets the money again with a correction
  there (`docs/stamp_books.md` of ledger-service).

## The tables

The store is `stamp_cash.db`. `requests` has one row per press of a customer or call to the desk, `payments` one row per
transfer with its state (`open`, `sent` or `withdrawn`) and the day it left in `sent_on`. Ids of requests start with `SQ-` and
ids of payments with `SM-`. The log lines of the job are under `stamp-cash`.
