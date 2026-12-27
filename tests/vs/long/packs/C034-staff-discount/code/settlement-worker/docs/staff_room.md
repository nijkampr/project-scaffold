# Discount room

Somebody on the staff pays an order in full and gets 20 percent of the lines that count back, as a credit, after it was
handed over.

- `periods` are four weeks each. What the discount of one person can come to in a period is 30 euro.
- A credit counts in the period its order is handed over in, and `day` on the credit is the day of that handover.
- What a person gets for a period is 20 percent of what they kept of the lines that count in it, and never more than the
  ceiling. A line that came back does not count. What a return takes off is what the person has got less what 20 percent of what
  they still keep comes to, up to the ceiling: somebody who still keeps more than the ceiling needs loses nothing by it.
- At 02:00 the run makes a credit for each entitled order that was handed over and has none, and a give-back for each
  return that has none. A credit can be 0 when the ceiling is reached.
- `credits` holds what was given: `open` until the transfer, `paid` after it.

## Putting it right

- `orders.entitled` and `lines.eligible` say what counts. What was passed on wrongly is put right there.
- The give-backs and write-offs of an order count in the period of its first credit.
- An `open` credit that is too much or too little is changed in place.
- A `paid` credit keeps its cents. When it was too little, the person gets another credit for the same order, with the
  difference as its cents and the first one in `corrects`. When it was too much we don't ask it back: the difference is a
  row in `write_offs`. What a person was paid too much is written off only once nothing open is left to take it from.
- A row in `givebacks` is only for goods that came back, and one that is there stays as it is.

The pay report follows new credits and give-backs by itself. It does not notice a change to a row it already has: put
the items there right as well (`ledger-service/docs/staff_payroll.md`).

## The store

All amounts are whole cents, days are written as `YYYY-MM-DD` and moments as `YYYY-MM-DDTHH:MM:SSZ`.

- `periods`: one row for each period of four weeks, with its `id`, its `first_day` and its `last_day`.
- `orders`: `order_no`, `staff` for the account the order is on, `placed_at`, and `entitled`, 1 where the person may have
  the discount on it, as the checkout passed it on.
- `lines`: `order_no`, `line`, `sku`, `cents` and `eligible`, 1 where the line counts.
- `handovers`: `order_no`, `part`, the `hall` it left from and `received_at`, when it was taken at the door.
- `returns`: `id`, `order_no`, `line` and `at`. One row for each line that was returned.
- `credits`: `id`, `order_no`, `staff`, `period`, `day`, `cents`, `state`, `paid_on`, and `corrects` for a credit that was
  made to add to an earlier one.
- `givebacks`: `return_id`, `order_no`, `staff`, the `cents` taken off and `day`, the day the run that wrote it was for.
- `write_offs`: `credit`, `cents` and `day`: what was paid too much and is not asked back.

## Running it and what it logs

    python3 -m settlement_worker.staff_room --store staff_room.db run --day 2026-05-01

`--day` is the day the run is for: it takes what came in before that day. A second run for the same day finds nothing
left to do. A night writes `run started`, one `credit made` for each credit, one `return counted` for each give-back, and
`run finished` with how many of each it made. Each line carries the ids it is about, so an order, a credit or a return
can be searched by its number. Logs are kept for a limited number of days, the store keeps everything.

## Who it works with

The discount room takes its facts from others and works out nothing about who somebody is or what an article is. The
checkout passes on each order on a staff account with its lines, and with that whether the person may have the discount
and whether each line counts (`checkout-api/docs/staff_prices.md`). The door passes on each handover when the goods are
taken in, and each return when something is brought back. `staff_pay` reads the credits and pays them
(`staff_pay.md`), and the pay report reads the periods, the credits and the give-backs
(`ledger-service/docs/staff_payroll.md`). Neither of the two changes what the room counted, apart from the state of a
credit and the day it was paid.

A question about one order is answered from this store and two logs: `order priced` and `line priced` of the checkout
say what was passed on, `credit made` and `return counted` of the run say what was done with it.
