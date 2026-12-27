# Staff list

Who may have the staff discount.

- HR sends a notice when somebody joins or leaves, and `notice` takes it. A leaver notice comes at the close of the
  last day.
- `staff` has one row for each person: the shop, `state` (`active` or `left`), `last_day` (the last day somebody is
  employed, empty while no end is known) and `changed_on`, the day of the last notice that changed the row.
- `state` says `left` once a leaver notice is in, which does not say that the last day is over. Somebody is on the staff
  up to and including `last_day`, whatever `state` says.

## Putting a row right

A row is changed in place by a command or a script. A notice is not kept by the module; what it said is in the log
lines.
