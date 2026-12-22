# Documents

All documents are plain text on standard output.

An amount that a person reads is shown with the currency it is in, as `money.format_amount` writes it.

## Numbers

An invoice has the number of its order, such as `INV-000012`. A credit note
has the number of its return, such as `CN-000003`. The `return` command prints
that number without the prefix, and `doc creditnote` takes it.

## Invoice

`doc invoice` needs a confirmed order. It shows the confirmation date, the due
date, the customer's order number when there is one, the customer with the
delivery address, one row per line with price,
discount and net value, the net total, the VAT per rate with the net it is
charged on, and the total.

## Credit note

`doc creditnote` shows the returned line, how many units came back, and the
net, VAT and total that are credited, with the reason of the return when one
was given.

## Statement

`doc statement` lists every confirmed order of one customer with its total,
what was paid, what was credited and what is open, followed by the sums. When
the customer is owed money, that sum is shown too. A row is in the
[currency](currencies.md) of its order and the sums are in EUR.

## Mails

The shop does not send mail. It writes the text, with the subject on the
first line, and whoever runs it sends it.

`doc confirmation` thanks the customer for a confirmed order and lists the
goods, the shipping and what is to be paid by when.

`doc reminder` is for a confirmed order with something open. It states what
was invoiced, paid, credited and is still open, and asks for payment within
`documents.reminder_days` days.

## Packing slip

`doc packing` lists quantities, SKUs and descriptions of the goods for the
warehouse. It has no amounts and no shipping line.

## Warehouse papers

None of these has an amount.

`doc purchase-order` goes to a supplier and is described with
[purchasing](purchasing.md). `doc delivery` is the delivery note of a confirmed order: the recipient, the
goods with their quantities and a line to sign for receipt. `doc labels` prints
one address label per box, up to 50. `doc pick-list` adds up, per product, the
units of the orders confirmed on a day. `doc count-sheet` is described with
[stock counts](inventory.md).

The delivery note and the purchase order end with the text of
`documents.footer`, when it is set.

## The letter head

Invoices, credit notes, statements, delivery notes and purchase orders start
with `shop.name` and
`shop.address` from the [configuration](config.md).
