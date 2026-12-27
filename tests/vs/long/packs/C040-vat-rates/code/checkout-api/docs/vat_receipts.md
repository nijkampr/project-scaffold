# The receipts of the checkout

Every order that is paid gets a receipt. Each line of it has the amount the customer paid, the rate of tax, and the tax
inside that amount. The shops pay that tax to the state, so it has to be what the law asks on the day of the sale.

- `lines` has one row per line of a receipt: `receipt` (`VR-100`), the order, the shop that sold, the product, the pieces,
  `cents` as paid, `percent`, `vat` and the day of the sale.
- The tax of a line is its part of the amount, to the cent, half a cent up. The tax of a receipt is the sum of its lines.
- The rate comes from the rates of `vat_rates` (`docs/vat_rates.md`), by the product and the day of the sale.
- A receipt is made once. An order that comes again is passed over.

## Taking orders

    python3 -m checkout_api.vat_receipts --store FILE take --rates RATES --file orders.jsonl

## Putting a line right

The amount a customer paid is never changed. When the tax on a line is wrong, `percent` and `vat` of that line are put
right in place; the receipt is not made again and no line is added. The books of the shops have the tax of a sale too, and
they are not changed from here: see `docs/vat_books.md` in the ledger service.
