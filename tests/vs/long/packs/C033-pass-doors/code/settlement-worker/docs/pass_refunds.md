# Refunds of a cancelled pass

A member who cancels gets back what he paid for days his pass will not run. The pass runs to the end of the day of the
cancel and no further.

- `charges` has the periods that were paid, `cancels` the passes that were cancelled and on what day.
- A period gives back the price times the days after the cancel day, divided by the days of the period, rounded down to
  a whole cent. A period that had not begun yet on the cancel day goes back in full.
- At 02:20 the run makes a refund for each paid period with such days that has none. On Tuesday and Thursday at 06:00
  the open refunds go to the bank.

## Putting a refund right

A refund that is `sent` is on the account of the member and never changes. A period has one refund row at most. What
support paid back from the desk is a row with the name of who did it, and settles that period.
