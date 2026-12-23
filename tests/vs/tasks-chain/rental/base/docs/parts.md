# Parts and ordering

Spare parts for the workshop: brushes, chucks, cords, filters.

## Stock

The number on the shelf is never typed in. It is the sum of every movement: what came in, what was used, what was lost and what a count
corrected. `part history CODE` shows them, so a difference can be traced to the day it arose.

A movement that would take the shelf below nothing is refused. Count the shelf first (`part count`) and book the difference.

## Reordering

A part has a reorder level and an order size. When what is on the shelf plus what is on its way is at or below the level, `part reorder`
lists it with the number to order: whole order sizes until the level is passed. A level of 0 means the part is not kept in stock.

## Orders

1. `order fill SUPPLIER` makes an order for everything that is short at that supplier, or `order new` and `order line` make one by hand.
2. `order show ORDER --file F` writes the paper that goes to the supplier.
3. `order send` fixes the order and works out when it should arrive from the supplier's delivery time.
4. `order receive` books a delivery, in parts if need be. The order is complete when every line is.

An order that has had a delivery cannot be cancelled. A line keeps the cost the part had when the line was made.

## New cost prices

`costs SUPPLIER FILE` reads a file with a code and a cost per line, separated by a comma or a semicolon, and shows what would change.
With `--write` it changes them. A line that cannot be used stops the whole file.
