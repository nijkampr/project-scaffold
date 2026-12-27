# Savings stamps: buying

Customers buy savings stamps with an order. A stamp costs 10 cents (`stamp_cents`), a card holds 50 (`card_stamps`), and a full
card is paid out with interest (see `stamp_pay`).

- What a customer paid for stamps comes in as an ask, from the app, the till of a shop or the device of a driver. `amount` is
  in the `unit` the sender uses.
- The app sells stamps in strips, so an amount in cents is a whole number of stamps.
- At 00:10 the run puts the stamps of the asks of the days before on the cards of the account: the card that is filling first,
  the oldest one first, and a new one when it is full. A full card gets the state `full` and the day in `full_on`.
- `buys` has what each ask gave and `parts` says on which card. The ask is gone once it is handled, so what it held is in the
  log lines only.

## Putting a card right

- A buy keeps what it gave. Stamps a customer should have had on top of it are another buy for the same order, with the first
  one in `corrects`. They go on the cards like bought ones, with a row in `parts`. No card holds more than 50.
- The desk has put some right by hand: a buy with `corrects` and the name in `who`. Those are settled.
- The books of the shops take over new buys of the nightly run, not one with `corrects`: that one needs its entry there
  (`docs/stamp_books.md` of ledger-service).

## The tables

The store is `stamp_buy.db`. `asks` is the inbox: an order number, the account, the shop, the amount with its unit, and `via`,
which is `app`, `till` or `door`. `buys` is what has been given, with `day` for the day of the sale and `made_on` for the night
it was handled. `cards` has one row per card with its count, and an account can have any number of full ones. Ids of buys
start with `SB-` and ids of cards with `SC-`. The log lines of the job are under `stamp-buy`.
