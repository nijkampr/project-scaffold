# Money back for what arrived in bad shape

The customer gets back what he paid for the pieces that were reported: the price on the line of his order, times the
pieces of the report. Not the price on the shelf today, and not the whole line when only one of three is broken.

- `lines` has the lines of the orders as they were charged, one for each article of an order.
- `reports` has what the reports module sends for each report.
- At 22:30 the run makes a refund for each report up to that day that has none. It also passes what was paid for the
  damaged pieces to the claims (`value_cents` there, see `docs/damage_claims.md` in the settlement worker): what the
  customer paid for them, whatever became of the refund.
- On Tuesday and Thursday at 06:00 the open refunds go to the bank (`paid`).
- Support sometimes pays a customer the difference by hand. That is a refund of its own with the name in `who`.

## Putting a refund right

- A refund that is still `open` is changed in place.
- One that was `paid` is on the statement of the customer's bank, so its row never changes. A customer who got too little
  gets the rest as a second refund for the same report, `open`. A customer who got too much keeps it: we do not ask a
  customer for money back.
- What support paid by hand counts. Nobody gets the same amount twice.
- The claims module keeps `value_cents` for each report. It is what the customer paid for the damaged pieces, and is put
  right with the refund.
- A command that runs in production has the store and the repo and no log lines. What it needs from those goes into a file
  in the repo.

## Looking a refund up

| Table | Columns |
|---|---|
| `lines` | `order_no`, `article`, `name`, `pieces` and `cents` for each piece |
| `reports` | `id`, `order_no`, `name`, `pieces` and the `day` it was reported |
| `refunds` | `id`, `report`, `cents`, `state` (`open` or `paid`), `day` it was made, `paid_on` and `who` |

The log has `report taken` when a report arrives from the reports module, `refund made` for each refund of the evening
run and `refunds paid` with the number that went to the bank. A warning about order lines that came late means the order
module was slow to hand them over; the refund is then made the same evening as long as they are there before the run.

A customer sees the amount in the app as soon as the refund is made, which is before it is paid. Support therefore gets
questions on the evening itself and again on the day the money arrives.
