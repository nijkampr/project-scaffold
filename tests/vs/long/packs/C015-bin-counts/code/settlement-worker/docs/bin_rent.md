# Rent of the bins

A shop pays for the room its goods take, by the bin and not by the piece or the product. `places` says what stands
where, in the order the goods came to the bin.

- On Monday at 06:00 each bin is charged once for the week that starts then. Where goods of two shops stand in one bin,
  the shop whose goods were there first pays all of it, as agreed between them: it is one bin.
- A week is charged once, so the run can be repeated.

## The tables

- `places`: hall, bin, article and shop. A bin with two rows is shared.
- `rent`: one row for a bin and a week, with the shop that pays it and the amount in cents, taken from
  `config/bin_rent.json`.

## Why one rent

A shared bin takes the room of one bin, so it is paid once. Splitting it was talked about and not wanted: the amount is
small, the statement would get a line nobody can check against the hall, and the two shops can share it out between
them if they like.

## Questions about the rent

A shop that asks why it pays for a bin is shown the row in `rent` and the two rows in `places`. Nothing is paid back
for a bin that stood empty for part of the week: the room was kept for the shop.
