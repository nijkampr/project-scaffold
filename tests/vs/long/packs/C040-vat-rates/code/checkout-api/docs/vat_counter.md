# The counter at the pickup points

A customer who picks up an order can buy a few things more at the counter. Those are sold on the spot, with a receipt of
their own, on the account of the shop the point belongs to.

- `receipts` has one row per sale: `VK-100`, the point, the shop, the day, the amount and the tax in it.
- `taxes` has the same money per rate: what was sold at that rate on the receipt, and the tax in it. A receipt prints these
  under the total.
- The rate of each thing comes from `products` of `vat_rates`.
- The things themselves are not kept. The till keeps what it needs for the money.
- The tax of a receipt is the sum of the tax of each thing, to the cent, half a cent up per thing.

## Taking sales

    python3 -m checkout_api.vat_counter --store FILE take --rates RATES --file sales.jsonl

## Putting a receipt right

The amount is what was paid and stays. When the tax of a receipt is wrong, its rows in `taxes` are replaced by the right
ones and `vat` of the receipt is their sum. The paper the customer has is not printed again. The books of the shops follow
`taxes`, but not by themselves: see `docs/vat_books.md` in the ledger service.
