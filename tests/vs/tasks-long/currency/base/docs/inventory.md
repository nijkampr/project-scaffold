# Inventory

## Movements

Stock is not a number that is edited. It is the sum of the movements of a
product, each with a reason, a date and a reference.

| Reason | When | Reference |
|---|---|---|
| `sale` | an order is confirmed, negative | order |
| `cancel` | a confirmed order is cancelled | order |
| `return` | goods come back | return |
| `receipt` | goods of a supplier invoice arrive | receipt |
| `count` | a count of the shelf differs | product |

The movement of a cancellation is dated as the confirmation of the order.

## Below zero

An order can be confirmed for more than there is. The stock then goes below
zero, which is the list of backorders.

## Counting

`inventory.stock.count` takes what is on the shelf and books the difference.

## Reordering

A product is listed by `api.reorder_rows` when its stock is below its reorder
level. That is the level of the product when it has one, set with
`product add --reorder-level`, and `stock.reorder_level` from the
[configuration](config.md) when it has none.

## What does not move stock

Drafts reserve nothing. The shipping line is not a product and never moves
stock.

## Stock value

The value of the stock at selling price is described with the
[reports](reporting.md).
