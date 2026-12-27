# Picking with a maximum

In the night before a delivery, at 04:00 on its day, the picking looks at each order of that day and takes off what is more
than the household can have. The hall does not pack it, the customer does not pay for it in the end, and a notice tells him.

- `orders` and `lines` come from the checkout. An order is `open` until it is picked. One that was called off before is
  `cancelled` and counts for nothing.
- The maximum is per household, per article and per hall (`quota-limits`). An article without a maximum is left alone.
- A maximum is for a week, Monday to Sunday, by the day of the delivery.
- What counts is what left the hall: the units on the earlier orders less those taken off them. The orders of one day are
  picked in the order they were placed.
- A household is one front door: the postcode, the house number and the addition.
- `removals` has a row for what came off an order, with the maximum it was judged by, in `limit_units`.

## Putting a removal right

A removal is what happened in the hall and stays as it is. Goods cannot be brought afterwards, so what came off without
cause is made good: `makegoods` gets a row for the removal with the number of units that should not have come off, less
what the desk already put back. A picking is judged by what had left the hall before it and by the maximum that held at the
moment it ran (`at`). A removal that was right has no row. The notices then tell the customer (see `quota_notices` in the
settlement).

A command that runs in production has the stores and the repo and no log lines. What it needs from those goes into a file
in the repo.
