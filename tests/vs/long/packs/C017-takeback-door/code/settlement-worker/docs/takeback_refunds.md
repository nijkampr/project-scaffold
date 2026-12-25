# Refunds for hand-backs

A customer gets back what he paid for what he handed to a driver, whatever the reason. A share that is no whole cent
is rounded up, in his favour.

- `lines` has the lines of the delivered orders: `cents` is what one of that line cost, and `pieces` how many single
  things one of it holds (a Christmas box of three is 3).
- `handbacks` is the copy of the hand-backs. `qty` is the number of single things the driver held.
- At 02:30 the run makes a refund for each hand-back that has none. On Monday and Thursday at 06:00 the open refunds go to
  the bank.
- A refund is `open` until it is sent, then `sent`, with `sent_on`.

## Putting a refund right

- An open refund that is wrong has its `cents` changed. One that nobody is owed gets the state `dropped`.
- A sent refund is never changed. What it paid too much gets a row in `write_offs`: we do not ask for it back. A refund
  has one write-off at most, whoever gave it.

## Who asks about a refund

The service desk reads this store to answer a customer. It can tell what was made, on which day, and whether it has gone to
the bank. A transfer takes the bank one or two working days after that, so money that was sent on a Thursday may be seen
on Monday. The desk does not make refunds of its own: what is promised on the telephone is written on the list of the day,
and finance decides. A customer who wants a new one instead of money is sent to the shop, which is a new order.
