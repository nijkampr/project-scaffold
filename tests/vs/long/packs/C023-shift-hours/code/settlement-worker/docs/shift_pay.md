# Driver pay

The carriers are paid for the hours their drivers were in.

- At 05:00 the run makes a line for each stint of the clocks (`docs/shift_clocks.md`) that ended before that day and has
  none. The minutes are rounded down to a quarter of an hour.
- `rates` has what an hour of a carrier costs.
- A shift of 9 and a half paid hours or more has meal money, a row in `meals` (`config/shift_pay.json`).
- On Tuesday at 06:00 the open lines and meals go to the carriers, one sum each.
- What the desk paid from petty cash is in `by_hand`. It is settled.

## The break

The agreement with the carriers counts the six hours in time a driver was in: what he was tapped out in between does not
count towards them. On more than six hours in, half an hour comes off in all, and what he was tapped out counts towards
that half hour.

## Putting pay right

- A line that was `sent` is money the carrier has, so its row never changes. The difference is a new line for the same
  driver and day, with the first one in `corrects`. It may be below zero: it comes off the next transfer.
- A line that is `open` may be changed in place (minutes and cents), or corrected like a sent one.
- Meal money goes the same way: a sent row stays, and a row with the difference is added, below zero when it was too much.
- No row is removed.
- The books of the carriers take over new lines by themselves in the same night, each once. When an `open` line changes
  after that, nothing tells the books (`docs/shift_books.md`).
