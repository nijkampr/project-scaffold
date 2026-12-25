# Cold write-offs

Goods that are held are thrown away, and the shop that sold them loses what they cost (`goods`). `cold-writeoffs` books it.

| Kind | Is |
|---|---|
| `writeoff` | the loss of a held order, below zero |
| `correction` | what puts it back or right, either way |

- At 03:10 the run books each hold of the days before that has no entry. It reads the holds from the store of `cold-holds`.
  A shop loses nothing on goods that quality released.
- On Monday at 07:00 each shop gets a statement over the week before. What is on a statement has left the house.

## Putting an entry right

An entry is never changed and never removed, on a statement or not. A wrong one gets a `correction` for the difference, so
that the entries of an order add up to what the shop should have lost.
