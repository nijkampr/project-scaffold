# Tags

Status: not built yet. An item can carry tags, short words to group things by.

1. `add <title> [--tag <name>]...` takes `--tag` as often as wanted. A tag is made of the letters a to z, digits and hyphens, at least one character. `--tag Work` is stored as `work`. A tag that is not like that is an error, and so is a `--tag` with no name after it, and so is a sixth distinct tag on one item. After an error nothing was added and the file is as it was.
2. The same tag twice on one item is kept once, in the position of its first appearance (`--tag b --tag A --tag a` gives `b`, `a`).
3. `list` appends the tags to the line of an item: `[ ] 3 Buy milk #home #errands`, in the stored order. An item without tags prints exactly as before.
4. `list --tag <name>` prints only the items that have that tag, in id order. The name is read like on `add` (`Work` finds `work`). When no item matches it prints `nothing matches #<name>` and returns 0. A name that is not a valid tag is an error, and so is `--tag` with no name after it.
5. `done` leaves the tags of an item as they were.
6. The file gets a version 2 with `"tags": [...]` in every item. A file is written as version 2 only when at least one item has a tag. Otherwise it is written as version 1, exactly as before. Version 1 files are read with no tags.
7. The docs `docs/cli.md` and `docs/format.md` and the changelog say all this, as `CONTRIBUTING.md` asks.
