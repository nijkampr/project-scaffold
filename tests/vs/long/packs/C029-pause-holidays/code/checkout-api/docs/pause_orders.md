# Standing orders

A customer with a standing order gets the basket every week, on the same day of the week and at the same hour.

- `standing` has a row per customer: the shop, the hall, the day (0 is Monday) and the hour. `basket` is what goes in it.
  The customer changes both in the app; a new day counts from the Monday after.
- `orders` has an order per delivery: `made` when it is ready to be picked, `delivered` once its day has come, `dropped`
  when the customer paused it.
- At 22:00 the job makes the orders of the coming days, and drops those of days the customer is away.
- Until 22:00 the evening before a delivery the customer can still change his mind: whoever pauses by then gets nothing,
  and whoever is home again by then, with "I am back" or a pause called off, gets the delivery.

## Putting a delivery right

A delivery we did not make to somebody who was home, and had said so in time, gets a voucher of 5.00 in `vouchers`, with
the day of that delivery. One voucher for a delivery: where a row is there, it has been dealt with. We do not drive it
later. We make no order for today or an earlier day, as the hall picked at 22:00 the evening before: a box missed today
gets the voucher. Rows of `orders` are not removed. A customer who was home too late for an order gets nothing.
