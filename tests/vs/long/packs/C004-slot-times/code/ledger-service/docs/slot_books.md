# Books of the delivery fees

Each shop has an account for the delivery fees of its customers. A fee it gets is positive, money that goes back to a
customer is negative.

- `feed` is what the settlement worker sends: `fee` for a charge (`slot_fees`) and `back` for a credit (`slot_late`), each
  with the id of the charge or credit in `ref`. At 03:20 the job books the new rows, an entry each.
- On Monday at 07:00 the statement of the week before goes to the shop. Its entries are closed from then on.

## Putting an account right

For each booking the entries of a shop add up to what was taken from the customer (charges that are not `dropped`, less the
`repayments`) less what was rightly given back: what support gave, and the late credits for a van that was late. A late
credit for a van that was on time is not the shop's to carry, also when the customer has had the money.

- No entry is changed or taken out. What is too much or too little gets a new entry on the open week: a `correction` with the
  id of the entry in `corrects`, or the `fee` or `back` that is missing.
- A charge or credit that is put right by hand is not sent again. Whoever changes one puts the books right too.
