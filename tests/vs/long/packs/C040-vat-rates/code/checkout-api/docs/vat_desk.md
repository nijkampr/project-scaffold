# The phone desk

Some customers order by phone. The desk has a small program of its own that makes their receipt, so a receipt from the
phone looks like one from the checkout.

- `lines` has one row per line of a receipt, like the checkout: `VD-100` is the receipt, `VE-100` a line of it. The shop of
  a phone order is `phone`.
- The rate of each thing comes from `products` of `vat_rates`.
- The tax of a line is its part of the amount, to the cent, half a cent up.

## Taking orders

    python3 -m checkout_api.vat_desk --store FILE take --rates RATES --file orders.jsonl

## Putting a line right

As at the checkout: the amount stays, `percent` and `vat` of the line are put right in place. The books follow, but not by
themselves (`docs/vat_books.md` in the ledger service).
