# Giving back the unused part of a plan

- `ends` has a row for each plan that was ended: the charge of the period it was in, what was paid for it, its first day, its
  length in days and the day of the end. The plan desk sends it when the end reaches us.
- At 01:00 the run makes a refund for each end of the days before that has none. A member gets back what was paid for the
  days of the period from the day of the end on, as a share of all its days, rounded down to the cent.
- On Tuesday and Friday at 06:00 the open refunds go to the bank.
- `takebacks` has what a member pays back of a refund that was too high. It goes off with the next debit.

## Putting a refund right

An `open` refund that is wrong is changed in place. One that was `sent` stays as it is: what was too much goes into
`takebacks`, what was too little into a new refund for the same charge. Where `takebacks` has a row, it has been dealt with.
Rows of `refunds` are not removed.
