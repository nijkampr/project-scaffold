# Cold credits

A customer whose cold goods were held gets their value back. `cold-credits` makes the credits and sends them.

- At 02:30 the run makes a credit for each hold of the days before that has none. It reads the holds from the store of
  `cold-holds`. A hold that was released takes its open credit with it (`cancelled`).
- `lines` has the cold lines of an order: how many were ordered, how many the pick station scanned as sent, and the price
  of one as the customer paid it. A station without a scanner leaves `sent` empty.
- On Tuesday and Friday at 10:00 the open credits go to the bank (`sent`).

## Putting a credit right

An open credit that has the wrong amount is changed in place. A credit that was sent stays as it is: we do not take money
back from a customer, and a mistake in his favour is ours. A credit that is missing is made by the run.
