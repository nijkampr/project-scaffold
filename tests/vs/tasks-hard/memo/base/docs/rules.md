# Rules

These apply to every change in this repo.

**Errors.** A bad argument raises a `ValueError` (or a subclass of it) with a message that names the argument.

**Time.** Code that needs the time calls the `clock` it was given and nothing else.

**Changes.** Every change updates the docs it touches and adds a line under `[Unreleased]` in `CHANGELOG.md`. Tests that exist stay green.
