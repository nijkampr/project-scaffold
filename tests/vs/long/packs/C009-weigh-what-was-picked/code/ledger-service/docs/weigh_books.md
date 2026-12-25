# Books for weighed goods

A shop is credited with the estimate when it sells. What the customer pays or gets back once the goods are weighed goes
on the account of the shop as well. `entries` has a row for each movement, below zero when it goes off:

| Kind | Is |
|---|---|
| `difference` | a settlement of the settlement worker, `ref` is its id |
| `correction` | puts another entry right, which is in `corrects` |

- `incoming` has the settlements as the settlement worker sent them. At 03:00 the run books the new ones. One that
  changes later does not come in again.
- On Monday at 07:00 every shop gets a statement of the week before, Monday to Sunday, and the money moves.
- What we write off for a customer is our own loss and is not on the account of the shop.
- The books have what the customer pays, to the cent: the entry of a settlement is its amount.

## Putting an entry right

- As long as the week is open, an entry can be changed in place.
- When the statement of its week was sent, entry and statement stay as they are, the shop has them on paper. The
  difference is an entry of kind `correction` in the week that is open now, with the wrong entry in `corrects`.
