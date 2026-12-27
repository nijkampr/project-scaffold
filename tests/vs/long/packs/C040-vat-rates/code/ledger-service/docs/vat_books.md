# The tax in the books of the shops

The books of a shop say for each sale what came in and how much tax is in it, per rate. The tax return is made from these
entries (`docs/vat_return.md`).

- `entries` has `VB-100`, what it is about (`ref`: a receipt `VR-`, a counter receipt `VK-`, a phone receipt `VD-` or a row
  of the refunds `VF-`), the order, the kind, the shop, the rate, `cents`, `vat` and the day of the sale or refund.
- Signs are as the shop sees them: a sale is money and tax in, a refund is money and tax out.
- At 03:10 the run books what is of the days before and has no entry yet. It reads the stores of the checkout, the counter,
  the phone desk and the refunds. A `ref` that has an entry is done with.
- A receipt with two rates has two entries.

## Booking

    python3 -m ledger_service.vat_books --store FILE book --day 2026-01-31 \
        --receipts R --counter C --desk D --refunds F

## Putting an entry right

An entry is never changed or removed. What is off is put right with entries of the kind `correction`, with the same `ref`,
shop and rate, for the difference: together with them the books say for each `ref` and rate what the store it comes from
says, with the sign as above. When money was booked under the wrong rate, one correction takes it out of that rate and one
puts it under the right one. The run does not do this by itself, and the stores it reads have to be right first.
