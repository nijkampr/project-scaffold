# Thank-you points

A line of an order that arrives without any mistake at the door earns a point, for the picker who picked the line. An order
with a mistake in it earns nobody a point. The points buy things in the canteen, nothing of them is paid as money.

- At 02:30 the run gives the points for the orders picked before, from the first day that counts (`from_day`, set on the
  host; `deploys show piece-praise prod`). The points of a line are given once.
- `points` has one row for a line of an order.

## Putting a point right

A point belongs to whoever picked the line: `picks` of the handhelds says who scanned it. A row of `points` with another
picker can be changed in place. No row is added or removed, and `day` stays.
