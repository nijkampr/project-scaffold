The export from our bank now starts with a byte order mark and `loader.load` refuses the whole file. Also, when a line in a file is wrong, the error we get is a confusing one and nobody can tell which line it is. Please fix the importer. How it has to behave is written down in docs/import.md.

Commit the result on the current branch (main). There is no remote, so don't push.
