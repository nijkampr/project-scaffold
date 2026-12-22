# Catalog

## Products

A product has a SKU, a name, a price in EUR without VAT, optionally a category,
a reorder level and a usual supplier. A SKU is used once and `shipping` is
taken by the shipping line.

`product list` shows the products on sale, `product show` one of them.
`product rename` changes the name. Lines that are already on an order keep the
description they had.

## Retiring

`product retire` stops the sale of a product. It takes no new order lines, an
order that holds it cannot be copied, and it is left out of the product list,
the price list and the reorder proposal. Its records, lines and stock stay.
`product restore` puts it back on sale.

## Prices

`product price` sets the current price, which new order lines take. With
`--date` the change records the day it was made; the price counts from the
moment it is entered, whatever that day is. `product history` prints every
change.

`product price-list --date D` prints for each product the price of the last
change entered with a day on or before D. A change without a day counts for
every day.

## Importing

`product import` reads a CSV file with the columns `sku`, `name` and `price`,
and optionally `category`. A new SKU is added; a known one gets the price from
the file, recorded with `--date` when given, and keeps its name and category.
One bad row refuses the whole file and names the line.

`find` looks a word up in the names of products, customers and suppliers. It
also finds a record by its SKU or number.

## Categories

A category only groups products. It is made the first time it is named, by
`product add --category` or `product category`. `category raise` raises every
price in it by a percentage, each rounded half up.
