# The books of the delivery plans

- `incoming` has every charge that was paid, as the settlement worker sends it: the member, the amount, the first day of the
  period and its length in days.
- `entries` is the account "plan income". At 03:20 the run books what is new.
- `stopped` has the charges that were given back, with the day from which the plan no longer ran.
- A charge that is given back in full, one that should never have been made, is stopped from its first day: `stop --charge
  <id> --day <first day of its period>`.

## Putting an entry right

Entries are never changed or removed: the accounts are closed every month. What is wrong gets an entry of the kind
`correction` with the difference, dated the day it is made. The command `stop` does this for a charge that is given back.
