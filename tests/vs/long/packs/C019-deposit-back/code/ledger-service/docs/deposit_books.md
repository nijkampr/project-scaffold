# Deposit books

The account of the deposit we have paid back. Finance takes the figures of the quarter from it, and it has to agree with the
bank.

- `incoming` has the payouts as the settlement worker sends them, each with the state it is in now.
- `entries` has one entry for each payout that is booked.
- At 03:10 the run books what came in and has no entry.

## Putting an entry right

The books are never changed by hand and no entry is removed. An entry that is missing is made by the run.

## Month end

- Finance adds up the entries of a month and sets them next to the lines of the bank statement. A difference goes on their
  list with the order it belongs to.
- An entry has the account the money went to and the number of the payout, so that each line of the bank can be found back.
- The log of the service has a line for each entry, with the payout and the amount.
