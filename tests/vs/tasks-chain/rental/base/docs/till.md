# The till

Cash only. Card payments go to the bank on their own and are not in the till.

## During the day

| Kind | What it is | Effect |
|---|---|---|
| `float` | Change put in | adds |
| `sale` | Cash taken in | adds |
| `expense` | Something paid from the till | takes out |
| `to_bank` | Cash brought to the bank | takes out |
| `correction` | A mistake put right, above or below zero, with a note | as given |

A payment on a rental is booked with `pay`. If it was cash, enter it as a sale as well: the till does not look at rentals.

## Closing

Count the till and close it, with the total (`--counted`) or with the coins and notes (`--pieces 5000x2 100x7`, values in cents). The
close records what the till should have held and what was counted. The count is where the next day starts.

A closed day takes no more entries. Put a mistake right with a correction on a later day.

`till export` writes the closings of a period for the bookkeeper, amounts in whole cents.
