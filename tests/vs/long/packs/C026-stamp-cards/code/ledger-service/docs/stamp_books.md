# The books of the shops: stamps

A shop holds the money of the stamps it sold until the card is paid out. `entries` has, per shop, what changed that:

| `kind` | `ref` | cents |
|---|---|---|
| `sale` | the buy | 10 for each stamp |
| `payout` | the payout | 5.50 off |
| `cash` | the payment | 5.50 off |
| `void` | the take | 10 a stamp off |
| `correction` | what it is about | with its sign |

- At 03:10 the run books what came in (`incoming`, filled by the feeds) and has no entry yet. An entry keeps the `day` of what
  happened, which is not the day it came in.
- On Monday at 07:00 each shop gets a statement, and every entry on it says which in `statement`. A statement that was sent
  is never changed.

## Putting an entry right

- An entry is never changed or removed. What is wrong is put right with a `correction` on the same shop, with the `ref` of the
  buy or payment it is about, its order number and today's day.
- A buy with `corrects` (checkout-api) is not in `incoming`. Its stamps are a correction here, 10 cents each.
- An entry that should have been on a statement and was on none goes on a statement of its own, sent at once. A shop does not
  wait until Monday for its money.

## The tables

The store is `stamp_books.db`. A row of `entries` has the shop, the kind, the id it is about in `ref`, the order number, the
cents and the day. A row of `statements` has the shop, the first day it covers, its sum and the day it went out. Ids of
entries start with `SE-` and ids of statements with `ST-`. The log lines of the job are under `stamp-books`.
