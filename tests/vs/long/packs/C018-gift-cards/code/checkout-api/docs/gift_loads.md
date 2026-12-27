# Money on a card that exists

Anybody can put money on a card: the owner, or somebody who wants to give him something (HB-2583).

- `loads` has one row for each, with the message it came with. A message that comes twice does nothing the second time.
- The night of the cards (`docs/gift_pay.md`) posts it as a `load` move, with the id of the load in `ref`. So it is on the
  card the next morning.
- At the counter of a shop the lady types the code that is on the card. The code is read the way the checkout reads it.

## What a row is

A load is money that was paid for a card that is out already, at the web shop or over a counter. It is not a sale: the row of
the sale in `gift_sales` stays as it was. A row keeps the card, the cents, the message it came with and the day. It says what
came in, so it is not changed afterwards, also when the money has been moved by hand since. The log line of a load has the
code as it was typed.

## When something is wrong

Start from the message and the row, then look at the account of the card (`gift_pay`): the `load` move has the id of the row
in `ref`. A load with no move was made after the last night of the cards and is on the card the next morning.
