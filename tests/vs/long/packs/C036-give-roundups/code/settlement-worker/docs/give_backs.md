# Round-ups that go back

A customer who gets his money back for all of an order gets the round-up back too. One who gets part of it back does not: he
gave to the charity, and the gift is not a share of the goods. The charity still gets its money, out of our own pocket, so the
payouts and the books do not change.

- `refunds` is what the desk paid back for the goods of an order, taken over each hour. An order can have more than one.
  `reason` is what the person at the desk picked.
- At 02:30 the run looks at the refunds of the days before and makes a row in `backs` for each order with a refund of the
  reason `whole` that has none. The amount is the gift of the order.
- On Tuesday and Thursday at 06:00 the open rows go to the bank.

## Putting a give-back right

A row that is missing is made as the run makes it: `open`, so that it goes out with the next transfer. One that was sent is
never changed or made again.

## The tables

- `refunds`: `id` (`RG-` and a number), `order_no`, `cents`, `reason` and `day`, the day the desk paid it.
- `backs`: `id`, `order_no`, `cents` (the round-up that goes back), `state` (`open` or `sent`), `made_on` and `sent_on`.
