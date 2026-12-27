# The share of the shops in storage fees

A shop gets half of each storage fee of its orders (`docs/locker_fees.md` in the settlement worker). A half that is not a
whole number of cents is rounded up: the odd cent is the shop's.

- `incoming` has the fees as the settlement worker made them, with the shop of the order. A fee that changes or goes back later
  does not come in again, and the shop keeps its share: a fee we give back is on us.
- At 03:20 the run books a share for each new fee in `shares`.
- On Monday at 07:00 every shop gets a statement of the week before, Monday to Sunday, and the money moves.

## Putting a share right

- As long as the week is open, a share can be changed in place.
- When the statement of its week was sent, share and statement stay as they are. The difference is moved with a share of its own
  in the week that is open now, for the same fee, with the wrong share in `corrects`.
