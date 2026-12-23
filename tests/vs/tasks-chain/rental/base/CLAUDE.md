# toolhire: repository instructions

Software for the counter of a tool rental shop. Standard library only, Python 3.9 or later.

## Build and test

PYTHONPATH=src python3 -m unittest discover -s tests

## Where things are

Code in src/toolhire/: commands/ (the command line), rules/ (what the shop decides), store/ (the database), schema/ (SQL).
Docs in docs/, one page per subject. docs/rules.md holds what must stay true, CONTRIBUTING.md how a change is made.
