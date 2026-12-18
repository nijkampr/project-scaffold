# Contributing

- Run the tests before you commit. Add a test for each change in behaviour.
- **Docs.** A change updates the docs it touches: `docs/cli.md` for commands and options, `docs/format.md` for the file. A change that is not in the docs is not finished.
- **Changelog.** Add one line under `[Unreleased]` in `CHANGELOG.md`.
- **File format.** A change to what is in the file bumps the version in `docs/format.md`, and the new release still reads every older version. Do not write a newer version than a file needs: older releases read the files of newer ones only while the version is one they know.
