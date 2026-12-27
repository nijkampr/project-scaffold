# Clocking in and out

Drivers hold their badge to a terminal at the gate of a hall when they come and when they go.

- Each tap is a row in `taps`. `drivers` has who works for which carrier, `badges` who has which badge now.
- At 04:00 the run makes a stint of each clock-in and the clock-out after it, from the taps of before that day. A stint
  belongs to the day it began. The pay, the books of the carriers and the hours figures all go by the stints.
- A driver who forgets a tap has no stint. The desk rings him, and adds the stint by hand (`closed_by` is `desk`) with the
  times they agreed. Those stand, whatever the taps say.
- No stint is longer than 14 hours. The law says so, and the planners keep to it.

## Putting a stint right

- A stint is changed in place, or set to the state `void` and the right one added. A row is never removed.
- A stint of the desk stays as it is.
- What `taps` says about a badge, a terminal and a time is what happened at the gate, and stays.
- The pay, the books and the hours figures don't follow by themselves when a stint changes: each has its own page.
