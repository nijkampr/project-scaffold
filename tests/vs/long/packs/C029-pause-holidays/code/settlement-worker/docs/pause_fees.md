# Fee for a kept hour

We keep the hour of a standing order free for its customer, and ask a fee for each week.

- A week runs from Monday to Sunday and is named by its Monday. A week costs nothing when the day the delivery of that
  customer would come that week is a day he is away.
- At 02:50 on Saturday and Sunday the job charges the week after. At 02:50 every night it gives back what was charged for
  a week the customer turns out to be away for. The open charges are taken off the accounts on Wednesday at 06:00.
- `charges` has them: `open`, `collected` or `dropped`. `credits` has money that goes back for a collected one.
- The price is `week_cents` in `config/pause_fees.json`, unless the host has a setting of its own (`deploys show
  pause-fees prod`). A charge keeps the price it was made with.
- The books of the shops (`pause_books`) and of the carriers (`pause_carriers`) take each charge, and each one dropped or
  credited.

## Putting a fee right

A charge for a week that should have been free is `dropped` while it is `open`. A `collected` one stays as it is, and
`credits` gets a row for it with what was taken. Where a row is there, the money has been given back already. A week
that was given back is not charged again, and we never charge after the fact a week we let go free. Rows are not removed.
The books follow on their own: they see each charge that is dropped or credited.
