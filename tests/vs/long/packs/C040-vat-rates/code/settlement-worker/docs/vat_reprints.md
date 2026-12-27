# A receipt once more

A customer who lost a receipt asks for it again, mostly for the books of a small business. A reprint is a copy of what
was charged then. It does not look anything up in the rates: a line that was sold at the old rate shows the old rate, also
when the rate has changed since, because that is the tax that was paid.

- `prints` has what each reprint showed. It is a record of what was shown and is never changed.

## Printing

    python3 -m settlement_worker.vat_reprints --store FILE take --receipts RECEIPTS --file asks.jsonl
