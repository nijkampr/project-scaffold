# The best-before promise

We tell a customer how many days a fresh pack still has when it reaches his door. This module writes down, for each
line of an order, what we promised for it. Picking and the money back go by that line and by nothing else.

## A line

- `products` has each product with its group and the list price of a pack in cents.
- `lines` has one row a line of an order: the hall that packs it, how many packs, the price of a pack that was
  charged (`unit_cents`), the whole line (`cents`), the promise in days, whether it was sold marked down, and the
  day the order was placed.
- The shop sends lines as they come in (`order --file`, one JSON object a line). A line that is sent twice is written
  once.

## The promise

The days are per group, in `config/shelf_promise.json`, unless the host has a setting of its own
(`deploys show shelf-promise prod`). The promise of a line is the one that held on the day its order was placed. When
the days of a group change, orders from before keep what they were told.

A pack that was marked down because its date was near is sold at the lower price, as it is. There is no promise on it
and no money back. A line is marked down when the pack was charged below the list price, and only then.

## Order again

The app has a button that puts the lines of an earlier order in the basket. The shop sends each with `again`, the id
of the earlier line, and with what it offers now: the packs, the day and whether the pack is marked down today. An
order again is a new order. The lines are priced as they are offered that day, and the promise is the one of that day.

## Putting a line right

A line is what the customer was told and charged. Money and price never change afterwards (`unit_cents`, `cents`,
`packs`, `day`). The promise and the mark are what we wrote down about it, and are corrected in place when we wrote
them down other than the rules above say. No money moves from here: the credit run reads these lines, see
`docs/shelf_credits.md` in the settlement repo.
