# memo: repository instructions

## What this repo is

A small Python in-memory cache with a size limit and an optional time to live. Standard library only. Other services call it, so a public function keeps its name and arguments.

## Boundaries

- No dependencies.
- Code that needs the time takes a `clock` argument. A test never sleeps.

## Build and test

```bash
PYTHONPATH=src python3 -m unittest discover -s tests
```

## Where things are

- Code: `src/memo/`. `cache.py` is the cache, `sizes.py` measures values.
- Rules and reference: `docs/`. `docs/rules.md` first, then `docs/cache.md`.
