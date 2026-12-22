# Making a change

The shop is used for real bookkeeping. A change is finished when the code, the
tests and the pages that describe it agree.

## Before you start

Each area page in `docs/` says what holds there; read the pages of the areas you touch.
Start with [architecture](docs/architecture.md) to find which areas those are.
A change usually reaches more places than the one it starts in: documents,
reports, exports and the journal all read the same records.

## Code

The code lives in `src/shop/`, one folder per area. The command line only
reads arguments and prints; the work is done in the area modules, which the
functions in `shop.api` also call.

Keep to the standard library and to Python 3.9. Nothing in `src/` reads the
clock, the network, the environment or a source of chance: a date is always an
argument. Give every query that returns rows an `ORDER BY`, so output does not
change from run to run.

An error that a user can cause is a `ShopError` with a message that fits on
one line.

## Tests

Write the test first and see it fail. Tests live in `tests/`, one file per
area, and use `unittest`. They run with

```
PYTHONPATH=src python3 -m unittest discover -s tests
```

A test makes its own database and configuration file in a temporary folder
and removes them afterwards. `tests/_support.py` does that.

## Docs and changelog

Describe the behaviour on the page of the area it belongs to, once. Link to it
from other pages instead of repeating it.

A change adds a line under Unreleased in `CHANGELOG.md`. `docs/cli.md` lists every command and option, and `docs/data.md` every column.

## Commits

One change per commit, with a message that says what is different for a user
of the shop.
