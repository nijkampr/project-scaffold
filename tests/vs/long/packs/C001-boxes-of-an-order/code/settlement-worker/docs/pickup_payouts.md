# Pickup payouts

A shop that is a pickup point gets 45 cents for each parcel it takes in. The till of the shop reads the label and that is
a row in `arrivals`. At 23:30 `day.close` writes the statement of the day for each point. The points are paid each month.

A statement that is wrong is written again with `day.close`: nothing is paid before the month is over.
