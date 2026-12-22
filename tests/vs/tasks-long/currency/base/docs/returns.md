# Returns and payments

## Returning goods

`return` takes units of one goods line of a confirmed order back and prints the
number of the credit note. A return is dated no earlier than the sale. More
units than were sold, less what already came back, are refused.

With `returns.window_days` set in the [configuration](config.md), a return
dated more than that many days after the order was confirmed is refused. A
script gets this check by passing `cfg` to `api.return_goods`.

## Reasons and restocking

`--reason` records why: `damaged`, `wrong-item`, `unwanted` or `other`. It is
printed on the credit note. Goods go back into stock unless `--no-restock` is
given, for units that cannot be sold again; the credit is the same either way.

`returns list` shows what came back and why, for the warehouse.

## Payments

`pay` books money received for a confirmed order, never more than what is open.
`--reference` keeps the reference of the bank statement with the payment, at
most 60 characters.
