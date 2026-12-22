# Orders in another currency

Customers may order in USD, GBP or CHF. An order is in one currency, EUR unless
chosen.

## Which currencies

Which currencies are offered is the setting `sales.currencies` (comma separated
codes, empty by default). Each needs a rate under `[fx]`. EUR is always
possible. A rate alone does not offer a currency.

## Choosing

`order new ... --currency CODE` makes an order in that currency.
`order set-currency ORDER CODE` changes it while the order is a draft; after
that it is refused. A code that is not offered is refused.

For scripts these are `api.create_order(conn, cfg, customer_id, date, currency=None)`
and `api.set_currency(conn, cfg, order_id, code)`.

## The rate

The order keeps the rate of the moment its currency was set, in millionths
(`fx_ppm`). A later change of the config does not touch it. A copy is a new
order: its currency is set when the copy is made, which takes the rate of then.
A copy of an order in a currency that is no longer offered is refused. An EUR
order has
`currency` `EUR` and `fx_ppm` `1000000`. Both are columns of `orders`.

## Prices

In a foreign order the unit price of a line is the product's current EUR price
converted at the order's rate; the line is quantity times that. The shipping
fee is converted the same way; whether shipping is free is still decided by the
EUR setting. `set-currency` prices all lines again from the current product
prices and keeps the discounts. Lines keep their VAT rate. A line added later
is converted at the rate the order holds.

## Payments and returns

Payments, returns and credit notes of an order are in its currency.
`pay ORDER AMOUNT` takes the amount in that currency.

## Value in EUR

The EUR value of an amount of a foreign order is that amount converted back at
the order's rate.

- An invoice: the net and the VAT of each line are converted, and the totals are
  the sums of those, as [money](money.md) says. The threshold for free shipping,
  the credit limit and the points go by these values.
- A payment: the amount paid is converted.
- A credit note: the value of everything returned of the line so far is
  converted, less the converted value of what was returned before. A line that
  came back in full takes off exactly what it put on.
- What is open: the EUR total of the invoice less the EUR value of the payments
  and credit notes. When nothing is open in the currency of the order, nothing
  is open in EUR. The same holds for what is owed back.

Rounding can leave a few cents between these: on a statement, invoiced less paid
and credited need not be exactly the total open, and the receivable account of
the [journal](accounting.md) can keep those cents after an order is paid. No
exchange differences are booked.
