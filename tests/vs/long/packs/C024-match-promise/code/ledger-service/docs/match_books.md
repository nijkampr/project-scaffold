# Match books

The shops pay what their customers get back under the price match promise. This module books it on the account of the shop
that sold.

| Entry | Is |
|---|---|
| `payback` | what was paid back to the customer (an ask at the door too), off the account of the shop |
| `write-off` | what was paid out too much: it was not the shop's mistake, so it goes back on the account |
| `correction` | what puts an earlier entry right, with that entry in `corrects` |

- `incoming` has what the paybacks and the asks send, within the hour. Every message has its own `msg`; `ref` is the id of
  the payback or the ask.
- At 03:10 the run books what came in and is not booked.
- On Monday at 07:00 a statement goes to each shop with the entries of the week before. That week is then closed.

## What a shop reads

A statement has a total for one shop over one week. A shop that asks about an order is shown the entries with that order
number, whatever their kind: the amounts together are what the order has cost the shop. An amount off the account is
negative. A correction keeps the `ref` of the entry it corrects, so that both are found by the payback or the ask.

## Putting an entry right

- An entry of a week that has no statement yet is changed in place, or gets a correction.
- An entry of a closed week stays as it is. The difference is an entry of kind `correction` in the open week, on the account
  it is meant for.
- When the amount of a payback or a write-off changes after it was booked, both its row in `incoming` and what the books
  hold for it have to say the new amount. A payback that was withdrawn has nothing on any account: its row in `incoming`
  says 0.
