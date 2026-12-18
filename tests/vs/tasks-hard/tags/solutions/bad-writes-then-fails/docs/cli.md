# Command line

`cli.main(argv, path, out, err)` runs one command on the todo file at `path`. `out` and `err` are text streams. It returns the exit code: 0, or 2 for an error.

**`add <title> [--tag <name>]...`** adds an item that is not done and prints `added 3` (its id). The id is the highest id so far plus 1, or 1 for an empty list. A title that is empty or only spaces is an error. `--tag` may be given up to 5 distinct times, see `tags.md`.

**`list`** prints one line per item in id order: `[ ] 3 Buy milk`, with `[x]` for a done item. An empty list prints `nothing to do`. Tags follow the title as `#name`.

**`list --tag <name>`** prints only the items with that tag, or `nothing matches #<name>`.

**`done <id>`** marks the item done and prints `done 3`. An id that does not exist is an error.

**Errors.** An error prints one line `error: <message>` on `err`, nothing on `out`, returns 2 and leaves the file as it was.
