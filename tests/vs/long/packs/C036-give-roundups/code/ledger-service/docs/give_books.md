# Books of the round-ups

The books say for each order what we hold for which charity. Each shop sees its own entries on its collecting sheet, and the
total per charity is what the website shows.

- At 03:10 the run books the gifts of the orders delivered before that day that have no entry: one of the kind `gift`.
- `totals` is the sum of `entries` for each charity, made again by each run.
- What is booked for an order and a charity is the sum of its entries. It is the gift of that order as the checkout has it, for
  the charity the gift is for, and nothing for a cancelled order or one with a gift of 0.

## Looking into a sheet

A shop that asks about its collecting sheet gives an order number or a sum. The entries of an order are in `entries` under
that number, each with the day of the run that wrote it, and the run on `gb-1` writes an `entry booked` line for every one.
The sheet of a shop is its own entries added up, so two shops never share a line. The command is
`python3 -m ledger_service.give_books --store FILE book --day DAY --gifts CHECKOUT`, with the checkout's store to read from;
it writes to the store of the books only. Lines are kept for two weeks, the entries for good.

## Putting an entry right

An entry is never changed or removed: the shops have it on their sheets. What is wrong gets a new entry, of the kind
`correction`, for the difference on the same order and charity (a charity that had a gift by mistake gets one below zero).

## The tables

- `entries`: `id` (`GE-` and a number), `shop`, `charity`, `order_no`, `kind` (`gift`, `correction` or `reversal`), `cents`
  and `day`, the day of the run that wrote the row.
- `totals`: one row for each charity, with the sum of its entries in `cents`. It is what the website reads.
