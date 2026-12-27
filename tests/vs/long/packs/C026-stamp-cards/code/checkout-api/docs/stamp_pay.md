# Savings stamps: paying with a card

A full card of 50 stamps cost 5.00 and is worth 5.50 (`card_cents`), the interest included.

- A customer chooses "use my full card" at the checkout. That is a row in `wants`, with what the basket came to.
- At 00:30 the run takes the wants of the days before and puts a full card of the account on the order: a row in `payouts`, at
  the value of the card. `full_cards` is filled by the feed of `stamp_buy`.
- The smallest order is 15.00, so a card always comes off whole.
- `rest` has money of a card that did not go off an order. The desk writes a row when an order came short. It goes to the
  customer's bank with the money run of Tuesday and Friday at 06:00, and the shop's account is not touched by it: the shop pays
  the card whole.

## Putting a payout right

- A payout stays as it is. What the order did not take and the customer has not had is a row in `rest` for that payout, `open`.
  One that has a row is settled.
- What a basket came to is not kept: a want is gone once it is handled. The log lines have it.

## The tables

The store is `stamp_pay.db`. `wants` is the inbox of the run, `full_cards` the cards it can choose from, with their state, and
`payouts` one row for each card that was put on an order, with the order number and the day. Amounts are in cents. Ids of
payouts start with `SP-`. The log lines of the job are under `stamp-pay`, one for each card that is put on an order.
