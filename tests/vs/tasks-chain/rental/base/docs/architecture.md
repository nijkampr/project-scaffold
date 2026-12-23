# Architecture

`cli.py` builds the parser from the modules in `commands/`. A command reads its arguments, calls `store/` and prints.

`rules/` decides things and does not know the command line: prices, late fees, whether a tool is free. A new way of handing out a tool asks
`rules/availability.py`.

One connection per command; it is committed when the command ends without an error.
