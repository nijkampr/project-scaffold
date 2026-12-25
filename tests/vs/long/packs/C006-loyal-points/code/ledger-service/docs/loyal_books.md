# What the shops pay for points

The shop that sold an order pays for the points of it, a cent a point (`cents_per_point`), into the pot the discounts are paid
from. `entries` has a row for each movement, above zero when the shop pays:

| Kind | Is |
|---|---|
| `charge` | the points of a delivery, `ref` is the grant of the checkout |
| `correction` | puts another entry right, which is in `corrects` |

- `incoming` has the grants as the checkout sent them, by the feed: the amount of the goods (`cents`), the points the customer got
  (`points`) and what the goods themselves gave (`base`).
- At 03:10 the run books what came in on the days before and has no entry. The entry has the day of the grant.
- On Monday at 07:00 every shop gets a statement of the week before, Monday to Sunday, and the money moves.
- Points taken back, lapsed or given by support are settled by head office at the end of the year, not in these books. So are
  points that are put right in the checkout after the fact: they are not fed to these books.

## Putting an entry right

- As long as the week is open, an entry can be changed in place.
- When the statement of its week was sent, entry and statement stay as they are, the shop has them on paper. The difference is
  moved with an entry of kind `correction` in the week that is open now, with the wrong entry in `corrects`.
- `incoming` is what was sent and stays as it is.
