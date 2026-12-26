# Plans of the rounds

A van takes orders from a hall to the doors. What it does in one go is a **round**, with a number of **stops**.

- `rounds` has a row per round: the day, the van, the driver and when it leaves the hall (UTC).
- `stops` has the doors of a round in the order they are driven (`seq`), with the order, the shop that sold it and
  `leg_minutes`, the driving from the door before (for the first one from the hall).
- The desk plans a week ahead. At 18:00 the breaks of the next day are put on the plan.
- `waves` says how often a day a van can go out. It is in `config/route_plans.json`, unless the host has a setting of
  its own (`deploys show route-plans prod`).

## Driving and breaks

A driver may not drive more than 4 hours and 30 minutes (`limit_minutes`) without a break of 30 minutes
(`break_minutes`). The break goes on the round after the last stop he can reach within that time, and it is a row in
`breaks`: `after_seq` is that stop, 0 for before the first. Loading at the hall is no break, and neither is waiting there.
A driver does at most nine hours, so one break is always enough.

## Putting a plan right

- A round of today or of a day to come is changed on the plan: the desk rings the driver.
- A day that is over stays as it was driven. A driver who was not given a break he had to have gets the time back, a row
  in `rest_owed` with the minutes of that break and the day it was noted. It is owed once for a day.
