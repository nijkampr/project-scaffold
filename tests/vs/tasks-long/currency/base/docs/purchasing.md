# Purchasing

Purchasing is what the shop buys. It is entered with the `supplier` and
`purchase` [commands](cli.md), or by a script through the [API](api.md).

## Suppliers

`api.add_supplier(conn, name, currency)` adds a supplier with the currency it
normally invoices in, `EUR` unless given.

`supplier add` takes it as `--invoices-in`, and a mail address for questions
with `--email`.

A product can name its usual supplier with `product supplier`, which the
[reorder proposal](inventory.md) uses.

`supplier show` prints one supplier with the products bought from it and the
invoices whose goods are awaited. `doc purchase-order` writes what the reorder
proposal wants from that supplier, with quantities and no prices.

## Supplier invoices

`api.record_purchase` takes the supplier's own invoice number, the date and a
list of lines. Each line is a product, a quantity and a unit price in the
currency of the invoice. The same number cannot be entered twice for one
supplier.

The invoice stores its currency and, in `fx_ppm`, the rate of that day taken
from the `[fx]` section of the [configuration](config.md). A EUR invoice has
the rate `1000000`. An invoice in a currency without a rate is refused.

The value in EUR is each line converted at the stored rate, added up.

## VAT

The shop does not split VAT on purchases: the accountant does that from the
paper invoice. The unit price is entered as it is to be booked.

A purchase does not change the selling price of a product. Prices are changed
with `product price`.

## Receiving goods

`api.receive_purchase(conn, invoice_id, date)` books the goods of an invoice
into stock. An invoice is received once, and in full. A short delivery is
corrected with a stock count. `purchase receipts` lists what came in.

## In the journal

A purchase invoice shows up in the [journal](accounting.md) on its invoice
date, whether the goods have arrived or not.
