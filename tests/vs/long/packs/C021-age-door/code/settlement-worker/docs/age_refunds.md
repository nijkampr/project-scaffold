# Refunds for goods that stayed in the van

When the driver does not hand over the goods for adults of a drop, the customer gets back what those goods cost.

- `drops` and `items` are the lines of each drop with the price the customer paid. What was refused is in the store of
  the door (`checkout-api`, `docs/age_door.md`), read by the run.
- Which article is for adults is what the checkout says (`checkout-api`, `docs/age_lines.md`). What has no limit is
  handed over also when the rest is refused: the customer keeps it and pays for it.
- At 02:30 `python3 -m settlement_worker.age_refunds --store FILE run --day YYYY-MM-DD --door FILE` makes one refund
  (`open`) for each refused drop of the days before that has none.
- Mondays at 06:00 `... send --day YYYY-MM-DD` sends the open refunds to the bank: `sent`.

## Putting a refund right

What a customer has been given for a drop is its refunds that are not `withdrawn`, less its `recoveries`, plus what the
desk paid from the `till`. It has to be what the refused goods cost.

- An `open` refund is changed in its row, or marked `withdrawn` when nothing is due. Nothing is removed.
- A `sent` refund is never changed. Too much is taken off the customer's next order: a row in `recoveries`
  (`refund`, `cents`, `day`, `who`). Too little goes out as a new `open` refund of the same drop.
- What the desk paid from the till is not paid again.

The books of the shops follow the refunds, see `ledger-service`, `docs/age_books.md`.
