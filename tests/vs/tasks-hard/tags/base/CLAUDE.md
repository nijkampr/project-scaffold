# todo: repository instructions

## What this repo is

A small command line todo list that keeps its items in one JSON file. Standard library only. Other tools read the file, so the format is a contract.

## Boundaries

- No dependencies.
- The command line never prints a traceback: a problem is one `error:` line (see `docs/cli.md`).
- The file format is versioned. See `docs/format.md` and `CONTRIBUTING.md`.

## Build and test

```bash
PYTHONPATH=src python3 -m unittest discover -s tests
```

## Where things are

- Code: `src/todo/`. `store.py` reads and writes the file, `render.py` formats lines, `cli.py` is the command line.
- Rules and reference: `docs/`. `CONTRIBUTING.md` says what a change has to update.
