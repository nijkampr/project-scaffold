# parcel: repository instructions

## What this repo is

A small Python library that prices parcel shipments and writes labels, invoices and a monthly report. Standard library only. The web shop calls it, so a public function keeps its name and arguments.

## Boundaries

- Money is whole cents (integers) everywhere. Never use floats for money. Enforced by the tests in `tests/test_money.py`.
- No dependencies.

## Build and test

```bash
PYTHONPATH=src python3 -m unittest discover -s tests
```

## Where things are

- Code: `src/parcel/`. Prices come from `quote.py`, the rate table is in `rates.py`, money helpers in `money.py`.
- Rules and reference: `docs/`. `docs/rules.md` first.
