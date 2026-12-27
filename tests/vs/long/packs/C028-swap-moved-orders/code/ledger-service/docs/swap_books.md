# Books of the changes of address

At 03:10 every row of `charges` and `write_offs` that has no entry yet gets one in `entries`, on the account of the hall the
order was placed with. `ref` is the id of the charge, or `W-` and that id for a write-off, which is money off. For each
order the entries add up to its charges less its write-offs.

## Putting an entry right

An entry is never changed and never removed. A difference is a new entry with the same `ref` and order, for the amount that
is missing or too much. A new charge or write-off needs nothing: the night run books it, unless it is booked already.
