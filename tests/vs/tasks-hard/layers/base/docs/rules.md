# Rules

These apply to every change in this repo.

**Errors.** A problem with a settings file raises `ConfigError` (a `ValueError`) with a message that names the file.

**Inputs.** `load` gets everything it reads as an argument. It never calls `os.getcwd()` or reads `os.environ`.

**Changes.** Every change updates the docs it touches and adds a line under `[Unreleased]` in `CHANGELOG.md`. Tests that exist stay green.
