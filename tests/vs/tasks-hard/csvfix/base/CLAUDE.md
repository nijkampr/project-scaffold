# tally: repository instructions

## What this repo is

A small Python library that reads expense files and adds them up. Standard library only. Other tools call it, so a public function keeps its name and arguments.

## Boundaries

- Money is whole cents (integers). Never use floats for money.
- No dependencies.

## Build and test

```bash
PYTHONPATH=src python3 -m unittest discover -s tests
```

## Where things are

- Code: `src/tally/`. `loader.py` reads files, `money.py` turns text into cents.
- Rules and reference: `docs/`. `docs/rules.md` first.
