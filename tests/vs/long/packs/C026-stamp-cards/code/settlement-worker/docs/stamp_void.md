# Savings stamps: cancelled orders

The stamps that were bought with an order that is cancelled come off again.

- `cancels` has the orders that were cancelled, `buys`, `parts` and `cards` are what the checkout sends.
- At 01:50 the run takes the stamps of the cancellations of the days before off the cards they went on (`parts`), a row in
  `taken` for each card. A buy from before February 2026 has no `parts`.
- A card that went on an order or was paid out stays as it is: its stamps come off the card that is filling. A full card that
  loses stamps is open again.
- The checkout takes `taken` over into its own cards by itself, each row once.

## Putting stamps right

Stamps that came off the wrong card go back there and come off the card they belong to. Change the rows in `taken`, or add one
with the number below zero for the wrong card and one for the right card, so that the sum per buy and card is what should have
come off. Put `cards` here equal to it. A card that has 50 again is full.

## The tables

The store is `stamp_void.db`. `cancels` has the order number, the day and in `by_whom` whether the desk or the customer did
it. `taken` has one row for each card that gave up stamps, with the buy, the number and the day. Ids of takes start with
`TK-`. The log lines of the job are under `stamp-void`.
