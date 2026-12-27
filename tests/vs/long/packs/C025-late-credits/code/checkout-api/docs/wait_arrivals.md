# Arrivals

The app of the drivers sends a tap when the driver is at a door: msg, drop, `tapped` (the clock of the device) and `at`
(when our server got it). `arrivals` has one row for a drop: when the driver was at the door, from the first tap.

Everybody who needs that time reads it here: the account page, the carriers' portal and the late credits.

## Looking a tap up

- `python3 -m checkout_api.wait_arrivals --store <path> show --drop DL-...` prints the arrival of one drop.
- The log of wait-arrivals has a line for each tap the service took, also one that was not the first of its drop, with
  what the message said and the charge of the battery. A phone that is nearly empty is the usual reason for a round with
  taps missing at its end, and dispatch looks there first when a driver says that he did tap.
- The app has one button at a door. There is no tap for leaving: how long a driver stayed is not something we keep.

## Putting an arrival right

- A row that does not say when the driver was at the door is changed in place. The msg stays.
- A command that runs in production has the store and the repo and no log lines. What it needs from those goes into a
  file in the repo.
