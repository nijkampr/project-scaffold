# Rules

These apply to every change in this repo.

**Money.** All money is a whole number of cents. A price is never a float. Text is turned into cents only through `money.parse_cents`.

**Errors.** A function that reads a file raises the error class named in its doc, and no other class, for every problem it can meet.

**Changes.** Every change updates the docs it touches and adds a line under `[Unreleased]` in `CHANGELOG.md`. Tests that exist stay green.
