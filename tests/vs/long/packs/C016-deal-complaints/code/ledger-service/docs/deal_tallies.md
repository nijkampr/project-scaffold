# Deal tallies

How many units each deal moves, a day at a time, for the people who choose next month's deals.

- The checkout sends a move for each change: what a basket takes of a product with a deal. An order that gets two more of it
  later sends a second move of two. A move says what changed, never what the order holds in all, so every move counts.
- `seq` counts up as they arrive.
- At 23:50 `run` adds the moves of the days before to `tallies`, and `position` has the `seq` it got to.

## In the log

The job is `deal-tallies`. `move taken` is one change the checkout sent, with its `seq`, the deal, the order and the units.
`counted` says how many the run of a night added.
