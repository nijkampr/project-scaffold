# Matches

A firm can offer to double what customers give to one charity in one month. The person on duty runs the match after the month
is over, once for the offer, and the rows in `matches` are the invoice to the firm.

- A match takes the gifts that count in that month the way the payouts do: an order that was delivered in the month and not
  cancelled, for the charity the gift is for (`checkout-api/docs/give_ups.md`).
- A row is made once for a month, a charity and an order.

## Running a match

The person on duty runs it on `ma-1`, with the month by its first day, the charity by its short name, the day of the run and
the checkout's store:
`python3 -m settlement_worker.give_matches --store FILE match --month MONTH --charity NAME --day DAY --gifts CHECKOUT`.
It writes one `matched` line with the sum of the rows it added. Running it a second time adds nothing for an order that has a
row already. The rows are the invoice, so whoever sends it reads them from the store, not from the line.

## The table

`matches` has `month` (the first day of the charity month), `charity`, `order_no`, `cents` (what the firm adds, the same as
the gift) and `day`, the day of the run.
