# What is on a card

`gift_pay` is the account of every card. `moves` has each thing that happened to it, and what is left is the sum of them.

| `kind` | Cents | When |
|---|---|---|
| `load` | plus | the card was sold, or money was put on it |
| `hold` | minus | an order was paid with it, at the checkout |
| `release` | plus | that order was called off |
| `giveback` | plus | something of that order did not come (`docs/gift_settle.md` in settlement-worker) |
| `lapse` | minus | what was left after the card ran out (`docs/gift_lapse.md` there) |
| `correction` | either | somebody put the card right |

- `pays` names the card each payment came from, with the message of the checkout.
- An order is paid with one card at most.
- A customer types the code of his card: the web shop takes it in small or large letters, with or without the dash.
- The money leaves the card when the order is placed. Who calls an order off gets back all that order took.
- A message that comes twice does nothing the second time.
- At 23:00 the night posts what the other modules made that day: givebacks, and later the rest. It reads their stores and
  writes only its own. What is posted is known by its `ref`, so a night can run again.

## Putting a card right

No move is ever changed or removed. A card that has too much or too little gets a `correction` move; `order_no` says which
order it is about, when it is about one. The desk does that by hand now and then, with `desk` in `ref`. When a row in
`pays` names the wrong card, set it right there: the desk and the shops look a payment up by it.
