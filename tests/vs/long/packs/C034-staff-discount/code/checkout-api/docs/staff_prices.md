# Staff prices

The checkout sends every order here. For an order on a staff account it writes what counts for the discount.

- `priced` has a row for each line: what it cost, whether the line counts (`eligible`) and whether the person may have the
  discount (`entitled`). It is what was passed on to `staff_room`.
- A person is entitled when they are on the staff on the day the order is placed, the last day included.
- Alcohol, tobacco and infant formula never count, of any kind or size. All else counts, also when somebody at home
  places the order on the account of the person on the staff.
- The article code says what it is: alcohol, tobacco and infant formula start with `SKU-ALC`, `SKU-TOB` and `SKU-INF`. Shelf
  prices are whole multiples of 5 cents.

## Putting it right

A line that was written wrongly is put right here as well as in `staff_room`: `entitled` and `eligible` are changed in
place, from what the log lines say, for the same lines as there. Nothing else of a line changes, and no line is added or
taken out.

## The store and the log

`priced` holds `order_no` and `line` (lines are numbered from 1, in the order of the message), `staff` for the account,
`sku` for the article, `cents` for the price of the line, `eligible` and `entitled` as above, each 1 or 0, and `at` for
the moment the order was placed. A line is written once: a message that comes a second time changes nothing in the store.

Every order the checkout sends gets a log line `order priced` with `order`, `staff` (`none` for a customer), `for` (the
delivery day the customer picked, `-` where the message names none) and `entitled`. An order on a staff account also gets
a `line priced` for each of its lines, with `order`, `line`, `sku`, `group` as the message gave it, `cents` and
`eligible`. The group itself is not kept in the store. The module runs on two hosts, `sp-1` and `sp-2`, and all lines of
one order come from the same host, so a search for an order has to look on both.

The command takes the two stores, because the staff list is read while an order is priced:

    python3 -m checkout_api.staff_prices --store staff_prices.db price --list staff_list.db --order '{...}'
