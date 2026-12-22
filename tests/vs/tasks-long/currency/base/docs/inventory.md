# Inventory

## Movements

Stock is not a number that is edited. It is the sum of the movements of a
product, each with a reason, a date and a reference.

| Reason | When | Reference |
|---|---|---|
| `sale` | an order is confirmed, negative | order |
| `cancel` | a confirmed order is cancelled | order |
| `return` | goods come back and are restocked | return |
| `receipt` | goods of a supplier invoice arrive | receipt |
| `count` | a count of the shelf differs | product |

The movement of a cancellation is dated as the confirmation of the order.

## Below zero

An order can be confirmed for more than there is. The stock then goes below
zero, which is the list of backorders.

## Counting

A count is opened with `stock count-start`, filled with `stock count-set` and
closed with `stock count-close`. Each line remembers the stock that was
expected when it was entered; entering a product again replaces the line.
Closing books counted less expected for every line, dated on the day of the
count, and a closed count takes no more lines. Products without a line are
left alone. `doc count-sheet` prints the sheet to walk around with.

For scripts, `inventory.stock.count` books the difference of one product at
once.

## Reordering

A product is listed by `api.reorder_rows` when its stock is below its reorder
level. That is the level of the product when it has one, set with
`product add --reorder-level`, and `stock.reorder_level` from the
[configuration](config.md) when it has none. A retired product is not listed.

`stock reorder` turns the list into a proposal. The quantity fills the stock up
to `stock.order_up_to`, or to the reorder level when that is higher. It names
the usual supplier of the product and the unit price on the newest invoice of
that supplier, in the currency of that invoice.

## What does not move stock

Drafts reserve nothing. The shipping line is not a product and never moves
stock.

## Stock value

The value of the stock at selling price is described with the
[reports](reporting.md).
