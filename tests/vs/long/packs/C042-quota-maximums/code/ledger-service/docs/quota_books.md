# Books of what was given back

The shop that sold an order holds the money for it, so a refund comes off the account of that shop.

- `incoming` has what is to be booked: the refunds of the settlement (`source` is `picks`) and the refunds the till of a
  pickup point paid out (`till`). `ref` is the id of the refund.
- At 03:10 the run books each of them once, as an entry of the kind `refund`. Money that went to a customer is below zero on
  the account of the shop.
- On Monday at 07:00 each shop gets the statement of the week before. An entry of a week with a statement is closed.
- `cents` of a `picks` row is the amount of the refund, as the settlement has it.

## Putting an entry right

For each refund in the store of the settlement, the entries with its id add up to minus its cents. An entry of a week that
has no statement yet may be changed in place. An entry of a closed week stays: add one of the kind `correction`, with the
difference, the old entry in `corrects`, and today as its day. A refund the settlement makes while a record is put right is
booked by the same command, by its id.
Every row of `incoming` has its entry. A row that has none gets one of the kind `refund`, with today as its day.
