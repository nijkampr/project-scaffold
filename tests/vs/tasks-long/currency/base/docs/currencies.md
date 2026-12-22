# Orders in another currency

Customers may order in USD, GBP or CHF. An order is in one currency, EUR unless
chosen.

## Which currencies

Which currencies are offered is the setting `sales.currencies` (comma separated
codes, empty by default). Each needs a rate under `[fx]`. EUR is always
possible.

## Choosing

`order new ... --currency CODE` makes an order in that currency.
`order set-currency ORDER CODE` changes it while the order is a draft; after
that it is refused. A code that is not offered is refused.

For scripts these are `api.create_order(conn, cfg, customer_id, date, currency=None)`
and `api.set_currency(conn, cfg, order_id, code)`.

## The rate

The order keeps the rate of the moment its currency was set, in millionths
(`fx_ppm`). A later change of the config does not touch it. A copy is a new
order: its currency is set when the copy is made. An EUR order has
`currency` `EUR` and `fx_ppm` `1000000`. Both are columns of `orders`.

## Prices

In a foreign order the unit price of a line is the product's current EUR price
converted at the order's rate; the line is quantity times that. The shipping
fee is converted the same way; whether shipping is free is still decided by the
EUR setting. `set-currency` prices all lines again from the current product
prices and keeps the discounts.

## Payments and returns

Payments, returns and credit notes of an order are in its currency.
`pay ORDER AMOUNT` takes the amount in that currency.

## Value in EUR

The EUR value of an amount of a foreign order is that amount converted back at
the order's rate.
