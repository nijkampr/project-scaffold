# Returns counted

At 23:40 the run counts, for each day, the orders that had something come back that day, for the planning of the pickup
points. An order with three things back counts once: it is one visit to plan for.

## The store and the log

`returns` holds one row for each thing that came back, with its `id`, the `order_no` it belongs to and `at`, the moment it
was taken back. `counts` holds a `day` and `orders`, the number of different orders with something back that day. A day
is counted once, after it is over, and the run then writes a line `counted` with `day` and `orders`. These figures are for
planning only: no money and no discount is worked out from them, and nothing of the pay report reads them.

    python3 -m ledger_service.staff_counts --store staff_counts.db run --day 2026-05-01

A figure for a day is not made again once it is there. Somebody who wants to know which orders are behind a figure
looks in `returns` for the rows of that day; the figure itself keeps only how many there were.
