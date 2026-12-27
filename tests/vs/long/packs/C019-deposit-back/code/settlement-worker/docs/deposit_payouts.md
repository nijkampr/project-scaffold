# Deposit payouts

The money for what a customer handed to a driver.

- `handins` is what the drivers took in (`docs/deposit_door.md` of the checkout), taken over as it comes in. `orders` has the
  account each order is on, and `customers` who asked for his money at once.
- At 02:00 the run makes a payout for each hand-in of the days before that is `taken` and has none, the amount by kind from
  the settings (`config/deposit_payouts.json`, unless the host has a setting of its own). Each account gets what was handed
  over on it.
- On Monday and Thursday at 06:00 the open payouts go to the bank.
- `by_hand` has what the desk paid from the till, in full. It is settled and gets no payout.

## Putting a payout right

- A payout that is `open` has not left yet. One that should not be made is set to `dropped`, one that is wrong is changed.
- A payout that was `sent` or `paid` is on the customer's account, so its row never changes. What was too much we don't ask
  back: it is a row in `write_offs`. What was too little is paid with another payout for the same hand-in.
- A payout is always above zero.
- The copy of a hand-in here does not follow a change made at the door later. Change it here too: the next run pays what
  this copy says.

## The customer's side

- A customer sees each payout in the app, with the state it is in, and finds the transfers on his bank statement. A weekly
  letter lists them (`docs/deposit_letters.md`).
- A customer who says money is missing is asked which day he handed the empties over and at which door. The hand-ins with
  their account, and the payouts of each, answer that.
- The log of the service has a line for each payout the run makes and one for each transfer, with how many payouts went
  and what they add up to. The transfer to the bank is one file: the bank takes it whole or refuses it whole.
