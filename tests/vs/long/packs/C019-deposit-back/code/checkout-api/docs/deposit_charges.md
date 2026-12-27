# Deposit charges

A customer pays a deposit on the bottles and cans he gets from us, when they are delivered. He gets it back when he hands
the empties to a driver (`docs/deposit_door.md`).

- The vans report each delivery. A report is a row in `drops`, what was on it is in `drop_lines`, and `drop_no` says which
  delivery of the order it was: 1 for the first. A van that loses its signal sends a report again, with a new report number.
- `products` says what is in an article: the kind of the container and how many there are.
- At 00:30 the run charges the deliveries of the days before that have no charge. A delivery without a bottle or a can
  gets none.
- `charges` goes to the customer's account with the direct debit of the week. A charge is never changed once it is there.
- `waived` has the deliveries the desk told a customer it would not charge. They are never charged.

## Putting a charge right

- A delivery that should have been charged and was not is charged when this is found: the run makes the charge then, with
  the day it is made. What was delivered counts, not the day of the charge.
- A charge that is too much is not changed or removed, the desk gives the money back by hand.

## What you see and whom you ask

- The log of the service has a line `drop taken` for each report that comes in, with its number, the order and the drop, and
  a line `charged` for each charge, with its amount. A night ends with `run finished` and how many charges it made.
- A customer who disputes a charge is asked what was delivered. The reports say what the driver had with him; the desk
  settles the rest, and says what it will not charge before the run does.
- A new article needs its row in `products` before a van carries it, or its deposit is not counted.
- The amounts per bottle and can are settings of the service (`config/deposit_charges.json`). A change in the law is a
  change there, released like any other.
