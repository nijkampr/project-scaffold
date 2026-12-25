# The letter about the points

Customers who asked for one get a letter each month with their points. At 04:00 the run sends it to every account that has
moves and no letter yet for that month.

- `moves` is fed by the checkout and the settlement worker: points given, spent, taken back, lapsed and brought over, each with
  its date. Card points have the date on the card.
- One letter per account and month, whatever happens after it. What comes later is in the next one.
- `letters` has what was sent. A letter is paper: nobody changes a row.

## Putting a letter right

A letter that was wrong is not sent again. The next month's letter has the points as they are then.
