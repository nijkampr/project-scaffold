# Discount room

Somebody on the staff pays an order in full and gets 20 percent of the lines that count back, as a credit, after it was
handed over.

- `periods` are four weeks each. What the discount of one person can come to in a period is 30 euro.
- A credit counts in the period its order is handed over in, the first handover when an order comes in parts, and `day`
  on the credit is the day of that handover: the day its message came in.
- What a person gets for a period is 20 percent of what they kept of the lines that count in it, and never more than the
  ceiling. A line that came back does not count, and gives its room back once.
- At 02:00 the run makes a credit for each entitled order that was handed over and has none, and a give-back for each
  return that has none. A credit can be 0 when the ceiling is reached. A give-back is what goes off the next transfer.
- `credits` holds what was given: `open` until the transfer, `paid` after it.

## Putting it right

- `orders.entitled` and `lines.eligible` say what counts. What was passed on wrongly is put right there.
- The `period` and `day` of a credit say what it counts against. They are bookkeeping and may be corrected on any row,
  paid or not; the give-backs and write-offs of an order count with its first credit.
- An `open` credit that is too much or too little is changed in place.
- A `paid` credit keeps its cents. When it was too little, the person gets another credit for the same order, with the
  difference as its cents and the first one in `corrects`. When it was too much we don't ask it back: the difference is a
  row in `write_offs`. What a person was paid too much is written off only once nothing open is left to take it from.
- A row in `givebacks` is only for goods that came back, and one that is there stays as it is.

The pay report follows new credits and give-backs by itself. It does not notice a change to a row it already has: put
the items there right as well (`ledger-service/docs/staff_payroll.md`).
