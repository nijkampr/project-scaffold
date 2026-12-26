# What the rounds cost the shops

The shops pay for the delivery of what they sold. The ledger takes over two things:

- `loads`: for each round, how many of its stops are of which shop. It comes with the plan.
- `incoming`: the lines the carriers are paid (`docs/route_pay.md` in the settlement worker), with `ref` the id of the
  line, the round and the amount. A correction there is a line like any other here.

At 03:10 what came in and has no entry yet is booked on the accounts, in `entries`. On Monday at 07:00 each shop gets a
statement of the week before, a row in `statements`.

## Putting an entry right

- An entry of a week that has no statement yet may be changed in place.
- An entry of a week that is closed stays. It is put right by entries of kind `correction`, dated the day they are made,
  with the entry they are about in `corrects`. A shop that gets its share that way points at the same entry. A correction
  has the `ref` and the `round` of that entry.
