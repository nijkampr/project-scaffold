# Matches

A firm can offer to double what customers give to one charity in one month. The person on duty runs the match after the month
is over, once for the offer, and the rows in `matches` are the invoice to the firm.

- A match takes the gifts that count in that month the way the payouts do: an order that was delivered in the month and not
  cancelled, for the charity the gift is for (`checkout-api/docs/give_ups.md`).
- A row is made once for a month, a charity and an order.

## The table

`matches` has `month` (the first day of the charity month), `charity`, `order_no`, `cents` (what the firm adds, the same as
the gift) and `day`, the day of the run.
