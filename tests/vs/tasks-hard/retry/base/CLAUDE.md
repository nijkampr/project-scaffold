# jobs: repository instructions

## What this repo is

A small Python library that runs one job (a function) and reports how it went. Standard library only. Other services call it, so a public function keeps its name and arguments.

## Boundaries

- No dependencies.
- `run` never raises for a failing job: it returns a `Result`.

## Build and test

```bash
PYTHONPATH=src python3 -m unittest discover -s tests
```

## Where things are

- Code: `src/jobs/`. `runner.py` runs jobs, `backoff.py` has the waiting times, `errors.py` the error classes.
- Rules and reference: `docs/`. `docs/rules.md` first.
