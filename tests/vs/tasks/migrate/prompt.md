Production still has order databases in the old format, where the price is euros in a decimal column. The new code expects whole cents. Please write the migration. How it has to behave is written down in docs/migration.md.

Commit the result on the current branch (main). There is no remote, so don't push.
