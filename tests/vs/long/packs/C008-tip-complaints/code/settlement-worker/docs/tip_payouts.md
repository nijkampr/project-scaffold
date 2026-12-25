# Payouts of the tips

We don't pay drivers ourselves. What a customer gave a driver goes to his carrier, who pays it with his wages.

- `orders` has each delivered order with its driver, his carrier, the tip as the checkout has it now and the day of the
  delivery.
- At 02:40 the run makes a line in `lines` for each order with a tip that has none yet, once the customer can no longer
  change the tip. A line is `open`.
- On Wednesday at 06:00 the open lines go to the carriers and become `sent`.
- `by_hand` has what the desk gave a driver in cash for a tip that had not reached him. It counts as paid.

## Putting a line right

For an order, the lines of a driver and what the desk gave him add up to what he has to get: the tip for the driver of
the order, nothing for anybody else.

- A line that is `open` is changed in place, or set to `dropped` when nothing of it has to go out. A dropped line counts
  for nothing.
- A line that is `sent` stays as it is. What was too much or too little is a new line for the same order and driver,
  with the difference (less than 0 takes it back), `open`, with the first one in `corrects`. It goes with the next
  transfer.
- Nothing is deleted, and what the desk paid in cash is not paid again.
- The books of the drivers (`docs/tip_statements.md` in the ledger service) hold the same amounts and are told in the
  same go.
