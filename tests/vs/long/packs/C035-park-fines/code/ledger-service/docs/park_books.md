# The books of the fines

One account per carrier, and `company` for what we bear ourselves. A positive amount is what the account owes.

| Kind | Is |
|---|---|
| `fine` | the fine of a charge of `park-recharge`, on the account it was charged to (`ref` is the charge) |
| `fee` | the handling fee of that charge |
| `decision` | what a town's answer to an objection takes off again (`ref` is the decision) |
| `correction` | puts an earlier mistake right |

- `incoming` has the charges as they came over, `decisions` the answers of the towns. A town answers `withdrawn` (the fine is
  gone, and `cents` is 0) or `reduced` (`cents` is what is left of the fine).
- The night run at 03:10 books what has no entry yet. A withdrawn fine comes off the account. A reduced fine comes
  down to what the town left of it, and the handling is done all the same.
- On Monday at 07:00 each account gets a statement of its week, and that week is closed.

## Putting an entry right

- An entry in a closed week stays. A `correction` in the open week, with the old entry in `corrects` where there is one, puts the
  account right. An entry of the open week may be changed in place.
- A charge made or changed by hand does not come here by itself. Its entries are yours to make, with the charge in `ref`.
- None is removed.

## Running it

`book --day` books the charges made up to that day and the decisions of the towns that came in before it, each one once: the
`ref` of an entry says what it was booked for. `statements --day` is Monday: each account gets the sum of its entries of the
seven days before, and an account that has its statement for that week is left alone.

The log has `decision received`, `entry booked` with the account, the kind and the amount, and `statement sent`.
