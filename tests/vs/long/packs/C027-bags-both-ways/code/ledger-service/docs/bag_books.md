# The books of the bags

Each hall has its books for the bags its benches pack in. `incoming` is what the checkout charged and hands over: the charge
(`ref`), the order, the hall, the kind of bag, how many, the cents and the day.

- At 03:05 the run books what came in of the days before and has no entry yet, on the day of the charge.

| Account | Is |
|---|---|
| `income` | what the hall earned on bags it sold |
| `levy` | what is set aside of a sold bag for the council, `levy_cents` a bag |
| `held` | the money of lent bags, that is owed to the customers until the bags are back |

- A cool bag, of any size, is lent: all of its money is `held`. Every other bag is sold: the levy is set aside and the rest is
  income.
- `levy_cents` is in `config/bag_books.json`, unless the host has a setting of its own. It is what the council asks.

## Putting an entry right

An entry is never changed and never taken out. A wrong one is put right with new entries for the same `ref`, in the books
of the hall and on the account they are about, with the difference as their amount, and in `corrects` the id of an entry of
that `ref`. What a `ref` has on each account of each hall, all entries together, is then what it should have been.

An entry follows the charge as it came in (`incoming`). What the checkout does with a charge afterwards, a repayment, a drop
or a change of its cents, is not booked: no entry is made for it, by a run or by hand, and the figures take that from the
checkout's store.
