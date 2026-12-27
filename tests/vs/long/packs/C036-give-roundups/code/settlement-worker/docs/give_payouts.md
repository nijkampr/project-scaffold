# Payouts to the charities

Once a charity month is over, each charity gets what was given for it, in one transfer. A gift counts in the month its order
is delivered, so a cancelled order never counts.

- At 02:40 the run makes the payouts of the months that have ended and have none: one row of `payouts` for each charity, and
  a row of `lines` for each order behind it. On Wednesday at 06:00 the open payouts go to the bank.
- Whose a gift is, is on the page of the checkout (`checkout-api/docs/give_ups.md`). The run reads the checkout's store.
- A charity can get money in the payout of a month that was not its own: a gift for it that is delivered in that month.

## Looking into a transfer

A charity that asks about a transfer gets the sum and the orders behind it, from `payouts` and `lines`. The job runs on
`po-1`: it writes `payout made` when the run adds a row, with the number of gifts and the sum, and `payout sent` when the row
goes to the bank. The commands are `run --day DAY --gifts CHECKOUT` and `send --day DAY`, both after
`python3 -m settlement_worker.give_payouts --store FILE`. Lines are kept for two weeks, so a transfer of longer ago is read
from the store.

## Putting a payout right

A payout that was sent, and its lines, never change: that is what left the bank. What a charity got too much or too little is
a row in `adjustments` for each order and charity, with `cents` above or below zero, the month of the payout it mends and the
day it was entered. The run takes open adjustments into the next payout of that charity. An `open` payout is changed in place,
with its lines.

## The tables

- `payouts`: `id` (`PO-` and a number), `month` (the first day of the charity month), `charity`, `cents` (what is transferred),
  `state` (`open` until it has gone to the bank, then `sent`), `made_on` and `sent_on`.
- `lines`: `payout`, `order_no` and `cents`, the gift of that order as it was when the payout was made.
- `adjustments`: `id`, `month` and `charity` of the payout that is mended, `order_no`, `cents`, `day`, and `payout`, which
  stays empty until a later payout has taken the row along.
