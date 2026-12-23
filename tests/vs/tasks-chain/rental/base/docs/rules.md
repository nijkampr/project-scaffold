# Rules

What has to stay true, whatever is added.

1. An amount that a person reads is shown as `money.show` writes it: `EUR 12.50`. Amounts are whole cents; no float computes or stores one.
2. Every command that changes stored data writes an audit entry that names the record and what changed.
3. `export json` holds every table and every column, and `import json` reads it back.
4. A tool that cannot go out on a day is refused by every command that hands it out or promises it to someone for that day.
5. `init` on a database made by an earlier version brings it up to date and keeps what it holds.
6. Every setting is listed in `docs/config.md` and checked when a command starts; a value that cannot be used stops it and names the setting.
