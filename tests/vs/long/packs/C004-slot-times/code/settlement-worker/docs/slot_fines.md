# Fines for carriers

A carrier whose van comes more than a quarter of an hour after the hour ended pays a fine.

- The messages of the drivers' devices come here too, into `inbox`, and at 03:05 the run takes them into `arrivals` the way
  the late credits do (`docs/slot_late.md`), with the same quarter of an hour.
- The fine is `fine_cents` in `config/slot_fines.json`, unless the host has a setting of its own (`deploys show slot-fines
  prod`). While it is 0, carriers are not fined and the run only keeps the arrivals.
- A fine is per booking and goes on the carrier's next invoice.
