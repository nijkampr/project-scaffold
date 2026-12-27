# Carrier accounts

What a carrier is owed for its drivers, on an account of its own.

- At 05:30 the run books each line of the pay run that has no entry yet: `pay`, or `correction` for a line that corrects
  another. Every line is on the account once.
- On Monday at 07:00 each carrier gets the statement of the week before: the entries booked in those seven days.

## Putting an account right

- A statement that was sent stays as it was, and so does an entry of its week. The difference is a new entry of the kind
  `correction`, booked today.
- An entry that is on no statement yet is changed in place, or corrected the same way.
- No row is removed.
- An account says what the pay says: for each driver and day the two add up to the same. New lines come over by
  themselves. A line that changed after it was booked needs its entry put right here.
- Meal money is paid with the transfer and is on no account here.

## Questions on the telephone

A carrier rings about one driver more often than about a sum. `python3 -m ledger_service.shift_books --store FILE account
--carrier NAME --from DAY --until DAY` prints what is on the account for each driver in those days of booking, and the sum of
it. It reads and changes nothing.

Mind which day is meant. `day` of an entry is the day it was booked, `work_day` is the day the work was done, and `from_at`
is when the work began. A statement goes by the day of booking, so a shift of a Friday that is booked on Saturday is on the
statement of that week, and one of a Sunday that is booked on Monday is on the next. A carrier that lays the statement beside
its own list of the week will see that at the edges, and it is no fault.

The transfer on Tuesday is a different sum from the statement of Monday: the transfer has every line that was still open,
whenever it was booked, and the meal money with it. Compare a transfer with the lines of the pay run that carry its day in
`sent_on`, not with a statement.
