# Invoices paid by card

A few accounts pay with a company card. The payment provider sends files of what was paid, and each line waits in
`card_inbox` until `take` has had it: the number of the file and of the line, the reference of the provider, the invoice
and the amount. Each payment has a reference of its own, and it is in `receipts` once, however often the provider sends
it.

At 22:45 the job takes what waits.

## The provider

The provider takes the money from the card the moment the customer presses pay, and tells us afterwards in its files. It
takes its own costs from what it pays out, once a month, so a receipt here is for the whole amount the customer paid. A
payment the customer disputes comes back in a file of its own, which finance handles by hand. Nothing of the card itself
is ever in a file or in the store.
