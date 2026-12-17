# parcel

Prices and documents parcel shipments for a small web shop. Python 3, standard library only.

- Run the tests: `PYTHONPATH=src python3 -m unittest discover -s tests`
- Command line: `PYTHONPATH=src python3 -m parcel quote <weight in grams> <zone> [--express]`
- Rules, rates and the public functions are in `docs/`. Start with `docs/rules.md`.
- Keep functions small and add a test for each new function. Do not add dependencies.
