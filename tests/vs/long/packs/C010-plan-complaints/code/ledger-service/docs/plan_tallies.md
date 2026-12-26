# What the carriers get

For a delivery on a plan the member pays the carrier nothing, so we do. A carrier gets 1.80 for every drop: each time one of
its vans stops at a door with goods. Two vans for one order are two drops and are paid as two, because two vans drove there.

`drops` is what the delivery planner sends. At 03:40 the run writes a row in `tallies` for each day and carrier that has
none. The amounts go out with the invoices of the carriers on Monday.
