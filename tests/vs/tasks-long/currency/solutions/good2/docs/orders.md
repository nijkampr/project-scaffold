# Orders

## The life of an order

| Status | Meaning | Can become |
|---|---|---|
| `draft` | being put together | `confirmed`, `cancelled` |
| `confirmed` | sold | `cancelled` |
| `cancelled` | off | nothing |

`order new` makes a draft for a customer. Only a draft takes new lines,
discounts or another delivery address.

## Lines

`order add` puts a product on the order at its current price and the current
VAT rate, and prints the line number. Lines are numbered from 1 within their
order, and that number is what `order discount` and `return` ask for.

A line keeps its price. A later price change of the product does not move it.

## Changing a draft

`order set-qty` changes the number of units of a line. `order remove-line`
takes a line off, and the lines after it move up one number. `order
set-address` picks another delivery address of the customer. `order
set-currency` changes the [currency](currencies.md) and prices the lines again.

`order reference` stores the customer's own order number, at most 40
characters. It is shown by `order show` and on the invoice. An empty text
removes it.

## Notes

`order note` adds a dated note to an order in any status, for the people who
handle it. `order notes` prints them in the order they were entered. A note is
not changed or removed, and it is not copied with the order.

## Lists and history

`order list` shows number, status, date, customer and reference, and can be
narrowed with `--customer` and `--status`. `order history` shows the status
changes of one order, read from the audit trail. A cancellation has no date, so
`-` stands in its place.

## Discounts

A discount is a percentage from 0 to 100 on one line, with at most two
decimals. Setting it again replaces the earlier one.

## Confirming

Confirming needs at least one line with goods, a date no earlier than the
date of the order and a customer who is not [blocked](customers.md). It does these in one step:

- adds the shipping line when a fee is due
- checks the [credit limit](customers.md) of the customer
- sets the confirmation date and the due date
- books the goods out of stock
- adds the order to the daily summary

## Shipping

The fee of `shipping.fee` becomes a line of kind `shipping` when the order is
confirmed. No line is added when the net value of the goods is above
`shipping.free_above`, or when the fee is zero. The shipping line bears VAT
like any other line. On an order in another
[currency](currencies.md) the fee is converted.

## Cancelling

An order with payments or returns cannot be cancelled. Cancelling a confirmed
order puts the goods back into stock and takes the order out of the daily
summary.

## Copying

`order copy` makes a new draft from an earlier order, the way a customer
reorders. A copy keeps every choice made on the original; prices are taken afresh.
The VAT rate is the current one too. The shipping line is not copied: it is
decided again when the copy is confirmed. An order that holds a
[retired](catalog.md) product cannot be copied, and neither can an order of a
blocked customer.

## The audit trail

Every change to an order writes an audit entry that names each field it set as `name=value`; an entry that records an amount also records `currency=`.

`audit show` prints one line per entry: the sequence number, the action and
the fields. The actions are `create`, `copy`, `add-line`, `set-address`,
`set-reference`, `set-currency`, `set-qty`, `remove-line`, `note`, `discount`, `confirm`,
`cancel`, `payment` and `return`. A value with a space
in it is quoted, and `-` stands for no value.
