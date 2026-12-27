# The lease of the vans

We lease the vans and pass the lease on, a day at a time. Each carrier has vans of its own on contract; it pays for every day
one of them is out, also when a round of another carrier had it that day. The contract is with the carrier, not with the driver.
Vans of the pool are our own cost and are not booked.

- `vans` has each plate, its carrier and the price of a day. `days` has each day a van was out, and in `driven_by` who had it.
- The night run at 03:30 books each day that is not booked to the carrier of the van.

## Running it

`book --day` books the days before that one which have no entry, one for each van and day. A van of the pool has no lease
here. The log has `lease booked` with the plate, the account and the amount.
