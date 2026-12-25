# Pallet returns

A carrier gets 8.50 for each pallet he brings back. The scan at the intake hall is a row in `arrivals`. At 02:40 the run
makes a credit for the arrivals of the days before and keeps in `position` how far it came, the way the crate refunds do.
The carriers are paid at the end of the month.

A credit that is wrong or missing is put right in place: nothing is paid before the month is over.
