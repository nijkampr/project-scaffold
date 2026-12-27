# The rates of tax

Everything we sell has a rate of tax. The checkout, the counter at the pickup points and the phone desk need it when they
put the tax on a receipt. This module keeps the rates, one store for all of them.

- `products` has what is sold, with `percent`, the rate of the thing.
- `changes` has a row each time the product office sets a rate, with `day`. A rate that is set holds from the next day, so
  the office types a change the evening before it starts.
- A price on a shelf or in the app has the tax in. A rate that changes moves the split, never the price.

## Taking a rate

    python3 -m checkout_api.vat_rates --store FILE take --file rates.jsonl

One line per rate: `{"sku": "P-101", "name": "rye bread", "percent": 9, "day": "2026-01-30"}`.

## When a rate is wrong

A row of `changes` is history. It is not rewritten or removed: the office sets the right rate again, which gives a new row.
