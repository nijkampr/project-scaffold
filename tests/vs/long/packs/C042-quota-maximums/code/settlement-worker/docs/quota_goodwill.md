# A voucher for a household that missed out

A household that did not get all it ordered gets a voucher of 2.00. One household gets at most one in seven days: on the
day of the removal or the six days before it, there is no second one. A household is counted the way the picking counts it:
one front door.

- `facts` has the removals of the picking with the address of the order.
- At 03:30 the run decides about each removal of the days before. `goodwill` has the decision: `given` with 200 cents, or
  `none` with 0.

## Putting a voucher right

A household that was refused while it had no voucher in the seven days gets it after all: the row becomes `given`, with 200
cents. Where one household was refused twice in a week, only the first gets one. A voucher that went out stays.
