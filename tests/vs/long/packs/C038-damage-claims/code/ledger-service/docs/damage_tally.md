# Pieces per carrier

The purchasing desk wants to know, at each contract talk, how much a carrier has broken since we started to count.

- `pieces` has a line for each report that arrives, numbered as they come.
- `tallies` has one running total for each carrier, from `since`. It is never set back: not on a Monday and not with a
  new contract. A new week or month goes on where the last one stopped.
- At 23:40 the run adds the lines that came in since the night before. `position` has the number it got to.

Nothing is paid or claimed from these numbers, and nothing in them is ever taken out again.

## Looking a count up

`pieces` has `seq`, `report`, `carrier`, `pieces` and the `day` the line came in. `tallies` has `carrier`, `pieces` and
`since`. The log has `tally counted` once an evening, with the day and the number of new lines. A night with no new lines
still writes that line, so a missing one means that the job did not run.
