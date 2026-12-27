# Paying the towns

Every notice is paid, also one we object to. A town asks less when the money is there within fourteen days of the date on its
notice, and the whole fine after that.

- `payables` has the notices as they came over: the whole fine in `cents`, the lower amount in `lower`, `dated` and `came_on`.
- The night run at 02:20 makes a payment in `payments` for each notice that came in and has none.
- The payments go out on Tuesday and Thursday at 06:00, all that are open. The money is with the town that day.

## Putting a payment right

- An `open` payment is changed in place.
- A `sent` payment has left. What a town still gets for that notice is a new line of the kind `rest`, `open`, for the
  difference. Its amount and that of the first together are what the town is owed. Money a town got too much we do not ask back.
- None is removed.

## Running it

`pay --day` takes the notices that came in before that day and have no payment. `send --day` is the transfer, on Tuesday and
Thursday: every `open` payment goes out.

The log has `payment made` for each payment, with the notice, the town and the amount. For a transfer it has one line,
`transfer sent`, with how many payments went and their sum, not which ones; the store has the day each one was sent.
