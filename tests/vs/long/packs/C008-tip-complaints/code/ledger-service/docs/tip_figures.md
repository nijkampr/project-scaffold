# Figures of the handovers

What the planners read: how many handovers each carrier made on a day.

- `arrivals` has each handover as the devices report it, numbered as they come.
- At 23:50 the run adds what came in since the last run to `counts`, on the day of the handover. `position` has the
  number it got to.
- It counts visits to a door and not orders: an order that needed two visits counts twice, and that is what the planners
  want to see.
