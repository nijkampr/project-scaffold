# Architecture

`cli.py` builds the parser from the modules in `commands/`; those of the back office are listed in `commands/office.py`. A command reads its arguments, calls `store/` and prints.

`rules/` decides things and does not know the command line: prices, late fees, whether a tool is free. A new way of handing out a tool asks
`rules/availability.py`.

The back office (parts, roster, till, tool care, driving) stands next to the rentals: it reads them and does not change them.

One connection per command; it is committed when the command ends without an error.
