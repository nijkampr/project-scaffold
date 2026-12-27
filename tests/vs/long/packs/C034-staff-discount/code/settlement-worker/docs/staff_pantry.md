# Team orders

A shop manager orders for the break room against the budget of the shop. `cents` on an order is what it cost, `paid` what
the budget paid of it: what is over the budget the shop pays from its till. Things can go back one at a time.

What comes back goes into the budget only as far as what the shop keeps of the order drops under what the budget paid,
and so never adds up to more than that. The run at 02:20 writes one row in `givebacks` for each return, which can be 0.

What a budget got wrongly so far stays as it is: a budget is closed with its month, and nothing of it goes to payroll.

## The store and the log

`orders` holds `order_no`, `shop`, `cents`, `paid` and `day`. `returns` holds `id`, `order_no`, `line`, `cents` for what
the thing that went back cost, and `at`. `givebacks` holds `return_id`, `order_no`, `shop`, the `cents` that went back
into the budget and `day`, the day the run that wrote it was for. All amounts are whole cents.

The staff discount of a person and the budget of a shop have nothing to do with each other: they share a repository and
no store, and an order of a shop manager for the break room is not on a staff account.

    python3 -m settlement_worker.staff_pantry --store staff_pantry.db run --day 2026-05-01

A night writes a log line for each return it counted, with the return and the order, so that a shop manager who asks why
a budget did or did not get something back can be answered from the store and the log of that night. A second run for
the same day finds nothing left to do, because a return that has its row is not counted again.
