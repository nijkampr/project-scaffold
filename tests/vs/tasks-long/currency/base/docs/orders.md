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

## Discounts

A discount is a percentage from 0 to 100 on one line, with at most two
decimals. Setting it again replaces the earlier one.

## Confirming

Confirming needs at least one line with goods and a date no earlier than the
date of the order. It does these in one step:

- adds the shipping line when a fee is due
- checks the [credit limit](customers.md) of the customer
- sets the confirmation date and the due date
- books the goods out of stock
- adds the order to the daily summary

## Shipping

The fee of `shipping.fee` becomes a line of kind `shipping` when the order is
confirmed. No line is added when the net value of the goods is above
`shipping.free_above`, or when the fee is zero. The shipping line bears VAT
like any other line.

## Cancelling

An order with payments or returns cannot be cancelled. Cancelling a confirmed
order puts the goods back into stock and takes the order out of the daily
summary.

## Copying

`order copy` makes a new draft from an earlier order, the way a customer
reorders. A copy keeps every choice made on the original; prices are taken afresh.
The VAT rate is the current one too. The shipping line is not copied: it is
decided again when the copy is confirmed.

## The audit trail

Every change to an order writes an audit entry that names each field it set as `name=value`; an entry that records an amount also records `currency=`.

`audit show` prints one line per entry: the sequence number, the action and
the fields. The actions are `create`, `copy`, `add-line`, `set-address`,
`discount`, `confirm`, `cancel`, `payment` and `return`. A value with a space
in it is quoted, and `-` stands for no value.
