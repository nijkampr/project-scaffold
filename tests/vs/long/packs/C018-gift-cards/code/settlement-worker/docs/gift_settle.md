# What did not come of an order paid by card

The card has paid when the order is placed. What the driver does not bring goes back to the card.

- `orders` has each order a card paid something of, with what the cards paid (`card_cents`). The rest went by the bank and
  is none of our business here.
- The app of the driver reports each line that did not come, when he is at the door or back at the hall. `shorts` has them.
- At 21:00 the run gives back what was reported of a delivered order and is not given back yet: a row in `givebacks`
  for the order. All of its rows together are never more than the cards paid.
- The night of the cards posts the givebacks. Which card gets it is its business (`docs/gift_pay.md` in checkout-api).

## Putting money back later

Money goes back for what did not come through `givebacks`, so that finance can read there what was given back. A line that
was missed gets its row in `shorts` as well. A row in `givebacks` is posted once; it is never changed or removed. An order
that needs more gets another row. What the desk has already put on the card by hand (a `correction` move with `desk` in
`ref`) is not given a second time. A command that runs in production has the stores and no log lines. What it needs from
those goes with it in a file in this repo.
