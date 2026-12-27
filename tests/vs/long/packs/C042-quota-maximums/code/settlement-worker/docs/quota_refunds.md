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

- A refund is right when what a removal got back, all its rows together, is its units times the price of its article number.
- An `open` refund is changed in place.
- One that was `sent` stays. When it was too low, the difference is a new `open` refund for the same removal, with the old
  one in `corrects`. When it was too high we do not take money back.
- A removal with a row in `by_hand` was settled at the till and stays as it is.
- The books of the shops take a refund once, by its id, and are put right after it (see `quota_books` in the ledger).
