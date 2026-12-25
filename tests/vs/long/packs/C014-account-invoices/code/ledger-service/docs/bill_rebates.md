# The volume rebate

An account that has 500.00 or more delivered in a calendar month gets 2% of it back.

- `deliveries` is what was delivered on account, with the day of delivery.
- The rebate is over the calendar month of the delivery, whatever the invoice day of the account and whenever its invoice
  went out. So the run of the first of the month takes exactly one month back.
- At 03:30 the job runs, and gives rebates on the first of a month only.

## Questions support gets

A rebate is worked out over what was delivered, not over what was paid, so an account that is late with a payment has it
all the same. A delivery that is credited later stays in the turnover of its month. An account just under the line gets
nothing for that month, and nothing of it is carried to the next one. What a rebate comes to is in `rebates`, one row for
an account and a month, and it is never worked out a second time.
