# Rosters

The planners put who works when in `rosters`. At 18:00 each driver who works the next day gets a word with his start.

A roster is a plan. What was worked, and what is paid, comes from the clocks (`docs/shift_clocks.md`).

## Looking at a week

`python3 -m checkout_api.shift_rosters --store FILE week --day DAY` prints what is planned in the seven days from that day, a
line for each driver. It reads and changes nothing.

The plan is what somebody was asked to do. It is not a record of what they did: a driver may come early, stay late, swap with
a colleague or not come at all, and the planners do not go back to change the roster afterwards. Nobody is paid by the plan.
What somebody was in for is in the stints of the clocks (`docs/shift_clocks.md`), and everything that has to do with money
starts there.

The times of a roster are rounded to half hours, so they are not the times at the gate either. When a carrier asks why a
driver's hours differ from what was planned, the answer is in the taps of that day, not in the roster. The desk has no way to
change a stint from here, and should not want one.
