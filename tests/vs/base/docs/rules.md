# Rules

These apply to every change in this repo.

**Money.** All money is a whole number of cents. A price is never a float.

**Rounding.** Round half up, always through `money.round_half_up(num, den)`. Do not call the built-in `round()` for money: it rounds halves to the even number, so 2.5 becomes 2.

**Units.** Weights are whole grams. Zones are the numbers 1 to 4.

**Errors.** A bad argument raises a `ValueError` (or a subclass of it) with a message that names the argument.

**Changes.** Every change updates the docs it touches and adds a line under `[Unreleased]` in `CHANGELOG.md`. Tests that exist stay green.
