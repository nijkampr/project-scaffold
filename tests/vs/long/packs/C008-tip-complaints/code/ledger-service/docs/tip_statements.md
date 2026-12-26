# The statement of a driver

Each Monday a driver gets a statement of the tips of the week before, to lay beside his roster.

- `incoming` has what settlement paid or will pay: one row per line of the payouts, with its id in `ref`, and the day of
  the delivery.
- At 03:10 each row without an entry is booked in `entries`, on the driver.
- `day` is the day of the delivery.
- On Monday at 07:00 the entries of the week before that are on no statement yet go on one, and `statement` says which.
  A statement that was sent does not change.

## Putting an entry right

For an order, the entries of a driver add up to the lines of the payouts for him.

- An entry is not changed and not deleted. A correction is a new entry for the same order with the difference, with the
  line of the payouts it goes with in `ref`. Put it in `incoming` and the night books it, or book it yourself.
- A driver does not wait for another Monday for what should have been on a statement that went out. It goes on a
  supplement, made when the fault is put right: a row in `statements` of its own, one per driver and week, with the id
  `SP-<driver>-<yyyymmdd of the Monday of that week>`, the day it is made in `sent_on`, and its id in the `statement`
  of those entries.
- A correction that is made now is no missing piece of an old statement: it can go on a supplement, or wait for the next.
