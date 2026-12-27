# Zone passes

Some towns have a clean air zone. A van that is not clean enough buys a pass for the day, and the pass is charged on in the
same way as a fine (`park_recharge.md`): to who had the van.

- `vans` is the register, `passes` has each pass with its `plate`, `day` and price, and in `driven_by` the carrier of the round
  that had the van, empty when none had.
- The night run at 02:40 makes a line in `charges` for each pass of a day before that has none.

## Putting a charge right

A pass charge is on no statement until the end of the quarter and is changed in place.
