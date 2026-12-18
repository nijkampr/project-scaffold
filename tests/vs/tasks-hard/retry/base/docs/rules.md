# Rules

These apply to every change in this repo.

**Errors.** A bad argument raises a `ValueError` (or a subclass of it) with a message that names the argument.

**Time.** Code that waits takes the waiting function as an argument (`sleep=time.sleep`), so a test never really waits.

**Changes.** Every change updates the docs it touches and adds a line under `[Unreleased]` in `CHANGELOG.md`. Tests that exist stay green.
