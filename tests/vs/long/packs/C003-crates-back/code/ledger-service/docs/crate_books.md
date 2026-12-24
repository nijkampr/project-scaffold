# Crate books

A shop holds the deposits of the orders it sold. When a crate comes back, the deposit goes off the account of the shop that
charged it. `entries` has a row for each movement, below zero when it goes off:

| Kind | Is |
|---|---|
| `charge` | a deposit the checkout charged, `ref` is its id |
| `refund` | a refund of the settlement worker, `ref` is its id |
| `correction` | puts another entry right, which is in `corrects` |

- `incoming` has the refunds as the settlement worker sent them. At 03:10 the run books the new ones. One
  that changes later does not come in again.
- `points` has the pickup points and the shop each belongs to.
- On Monday at 07:00 every shop gets a statement of the week before, Monday to Sunday, and the money moves.

The store keeps the refunds of three weeks. The charges stay as long as the crates are out.

## Putting an entry right

- As long as the week is open, an entry can be changed in place.
- When the statement of its week was sent, entry and statement stay as they are, the shop has them on paper. The amount is
  moved with entries of kind `correction` in the week that is open now: one that takes it off the wrong account and one that
  puts it on the right one, both with the wrong entry in `corrects`.
