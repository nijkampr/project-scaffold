# Round-ups at the checkout

On the basket page a customer can tick a box to round the total up for the charity of the month. The difference is the gift.
The job `give-ups` runs on two hosts, `gu-1` and `gu-2`; either can take an order.

- `months` has the charity months. A month starts on a Monday and lasts four weeks.
- `turns` has what the office entered: from `from_at` (UTC) on, `charity` is the one on the screen. A month begins with a turn,
  and the office enters another one when a charity steps down during a month.
- `gifts` has one row for each order with the box ticked. `charity` is the one the gift is for, `total_cents` the total at the
  checkout, `deliver_on` the day of delivery, `state` is `ok` or `cancelled`. An order of the old shop system (`W-004711`)
  has an empty charity: that system sends none, and the gift is for the charity of the day it was placed.

## Looking into an order

The number of an order is in every line about its gift, so `logs give-ups --grep` with the number shows what happened to it:
the box being ticked, the order coming in, a call to cancel it and a new total from the door, as far as each happened. The
basket before that has a number of its own (`BK-`), which the order does not repeat. Both hosts write to the same job, and
each says `worker started` when it comes up. A line `basket page slow` is about how long the page took and about nothing
else. Lines are kept for two weeks; what is older can only be read from the store.

## Whose a gift is

A gift is for the charity that was on the customer's screen when he ticked the box, whenever the order is placed or delivered.
A basket can be open for hours before the order is placed. The page takes the charity from `turns` as it is at that moment and
writes `offer ticked` to the log; when the order is placed the row is made (`gift kept`).

## What a gift is

`cents` takes the total up to the next whole euro. A total that is one already gives 0.

A gift of a cancelled order is never taken from the card. The row stays.

## Putting a gift right

A row of `gifts` is what we take from the card and what the other modules read, so it is changed in place: the charity or the
cents. The rest of the row stays as the checkout made it, `state` too. Nobody is charged twice, and no row is added or removed.

## The tables

- `months`: `first_day` and `last_day` of each charity month, both days included.
- `turns`: `from_at`, the moment a charity took the screen; `charity`, its short name; `why`, what the office wrote down.
- `gifts`: `order_no`, `shop`, `charity`, `step` (100 or 500, what was chosen), `total_cents`, `door_cents` (empty when nothing
  was missing), `cents` (the gift), `state`, `placed_at` (UTC) and `deliver_on`. All amounts are whole cents.
