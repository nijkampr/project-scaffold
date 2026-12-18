# layers: repository instructions

## What this repo is

A small Python library that builds the settings of an application from several layers (defaults, files, environment, command line). Standard library only. Applications call it, so a public function keeps its name and arguments.

## Boundaries

- No dependencies.
- `load` never reads the current folder or the real environment on its own: everything comes in as an argument.

## Build and test

```bash
PYTHONPATH=src python3 -m unittest discover -s tests
```

## Where things are

- Code: `src/layers/config.py`.
- Rules and reference: `docs/`. `docs/rules.md` first, then `docs/config.md`.
