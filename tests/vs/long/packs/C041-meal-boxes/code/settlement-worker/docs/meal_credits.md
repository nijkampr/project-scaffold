# Meal boxes: money back

When an ingredient was not in the box, the customer gets back what the shelf asks for that article: the price of the pack
(`shelf_cents`) times the packs that were missing. It is the article the box should have had, not another one.

- The handheld sends `miss` for each ingredient that was not there, with the name on the label and the
  article number (`sku`). `misses` keeps both as they came.
- The job at 11:00 makes a credit for each miss that has none, so a miss of this morning is paid for at 11:00 and not
  before.
- `credits` is `open` until the transfer of Monday 06:00 takes it, and `paid` after.
- Support may give money back by hand, with a name in `who`. Those rows count: a miss is never paid for twice.

## Putting a credit right

A credit that is `open` is changed in place. A `paid` one is on the customer's card and its row never changes: when it was
too little, the difference is a new credit for the same order and name. When it was too much, we leave it.
