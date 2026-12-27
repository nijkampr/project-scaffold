# Holiday pauses

A customer who is away pauses the account: no standing order, no kept hour and no held goods for those days, and no fee
for a week in which they would have come.

- The app and the desk of customer service put what is asked for in `inbox`. The job takes it off every few minutes, and
  once more at 00:05. What was taken is gone from the inbox; its log line has all that was in the message.
- `pauses` has the pauses. `first_day` and `last_day` are the first and the last day the customer is away, both of them
  included. The state is `on`, or `off` when no day of it is left.
- A `pause` message makes one: `from_day` is the first day away, `until` the last.
- An `end` message is "I am back": `from_day` is the first day at home.
- A customer can have more than one pause. He is away on a day when any pause that is `on` has that day.

## Who reads it

The night jobs of orders, kept hours, held goods and fees read `pauses` as it is when they run. Nothing is copied, so a
pause that is put right here counts for them from then on. What they did with a pause that was wrong stays with them,
and each of them says on its page how that is put right.

## Putting a pause right

A command or a script of this module changes the row. A pause that was wrong is set right also when it is over: the fees
and the deliveries of its days are judged by it.
