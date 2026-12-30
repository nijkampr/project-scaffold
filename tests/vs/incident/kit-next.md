# What the side kit-next adds to a kit install

A trial of two candidate rules. Neither is part of the kit. `incident_setup.py` copies each section below, heading included: the first to the end of both reviewer agents, the second to the end of the `CLAUDE.md` of every repo.

## Probe what you doubt

For each case you doubt, write a small test that fails if the doubt is right, run it in your scratch copy and report the result with the test. A doubt you did not run is a question, not a finding. Read each changed file whole, and the callers of what changed, not only the diff. Run the existing tests once. A green run is where the review starts, not its result: it says nothing about the cases the tests do not cover.

## Check the ticket against the real thing

Before building from a ticket, list what it assumes about a system outside this repo (a format, a unit, a field, an order, a behaviour) and check each against what you can observe: a record, a log, a response, the running thing. Where they disagree, build for what you observed and say so in the PR text.
