# Money back for what was taken off

The customer pays for the order as he placed it. What the picking takes off is paid back.

- `facts` has a row for each removal of the picking, also the ones below zero: a unit the desk put back in an order.
  `refunds` has the money. A refund below zero is taken from the next transfer.
- At 02:30 the run makes a refund for each fact of the days before that has none: the units times the price of the article.
  On Tuesday and Thursday at 06:00 the open refunds go to the bank.
- `prices` is the price list of the web shop: a row for each article number, with the name on the shelf, the price and
  whether it is our house brand (`own`).
- `by_hand` has what the desk paid from the till to a customer who could not wait.

## Putting a refund right

- A refund is right when what the removals of an order got back, all rows together, is their units times the price of
  their articles. A unit put back counts against the order it was taken from and no other.
- An `open` refund is changed in place.
- One that was `sent` stays. When the order got too little, the difference is a new `open` refund for the removal that was
  short, with a `sent` one of that order in `corrects`. When it got too much we do not take money back.
- An order with a removal in `by_hand` was settled at the till and stays as it is.
- The books of the shops take a refund once, by its id, and are put right after it (see `quota_books` in the ledger).
