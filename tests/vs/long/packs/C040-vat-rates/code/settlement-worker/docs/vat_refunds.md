# Refunds with their tax

Support gives money back for a line of a receipt: a bottle that leaked, a bag of apples that was bruised. The customer gets
money, and the shop gets back the tax that was inside it.

- `refunds` has a row per press. `kind` is `refund` for money that went back, and `reversal` for a refund that was taken
  back again, with `of_refund`. Both have positive amounts; the kind says which way they go.
- `percent` is the rate of the line, so a refund has the rate that was charged, whatever the rate is now.
- `vat` is the tax inside the money of the row, to the cent, half a cent up.
- Support types the amount. A line can have several refunds, until it has had back what was paid for it.

## Taking presses

    python3 -m settlement_worker.vat_refunds --store FILE take --receipts RECEIPTS --file presses.jsonl

`{"line": "VL-12", "cents": 100, "day": "2026-01-30"}` asks a refund, `{"refund": "VF-3", "day": "2026-01-30"}` takes one
back.

## Putting a refund right

Money that went to a customer is not changed, and no second refund is made. When the tax of a row is wrong, `vat` is put
right in place. A reversal has the tax of the refund it takes back. The books follow, but not by themselves
(`docs/vat_books.md` in the ledger service).
