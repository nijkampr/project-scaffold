# Orders on account and agreed prices

An account pays the price that was agreed with it, not the price of the shop.

- `agreements` has what sales agreed: an account, a product, the price of one, and `from_day`, the first day of delivery
  it holds for. An agreement holds until the next one of the same account and product starts.
- `lines` has what was ordered, a row for each product of an order. `deliver_on` is the day of delivery, `kind` is
  `event` for a catering order and `goods` for all other.
- At 22:30 the job `price` gives each line of the next day the price agreed for that day. A line that is `cancelled` gets
  none, and one that is cancelled later keeps what it had and is never invoiced.

## Putting a price right

- A line here is ours, so `cents_each` is changed in place, whatever became of the line since.
- The invoices keep their own copy of what was delivered (`docs/bill_invoices.md` in settlement-worker). That copy does
  not follow a change that is made later: whoever changes a price here sees to the invoices as well.

## What the log lines say

The shop writes `line ordered` when an account orders, `line cancelled` when it calls a line off and `line delivered` once
the driver has been. The job writes `line priced` for each line it gave a price, with the agreement it took and the number
of cents. Sales gets `agreement entered` for each price it puts in. The lines of the portal are kept two weeks, like all
log lines, and the store keeps an agreement for good: an old one is never changed or taken out, a new one is added.
