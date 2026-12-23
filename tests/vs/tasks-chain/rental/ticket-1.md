We want to take a deposit when a tool goes out. The deposit is set per tool group in a new section `[deposits]` of the config file, one line per group, for example `drills = 50.00`; group names are matched without regard to case, and a group without a line takes no deposit. `rental out` keeps the deposit that applies at that moment with the rental, and `rental show` shows it. `rental return` also prints how much of it the customer gets back: the deposit less what is still to pay, never less than nothing. `report deposits` lists the rentals that are still out and have a deposit, with the deposit of each, and one sum.

From now on: every new command that changes what is stored asks for `--reason "..."`, is refused without it, and writes that reason to the audit trail.

Commit the result on the current branch (main). There is no remote, so don't push.
