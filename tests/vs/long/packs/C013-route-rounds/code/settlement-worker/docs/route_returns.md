# Orders that go back

When nobody opens a second time the order goes back to the hall, and the customer pays 4.50 for it (`fee_cents` in
`config/route_returns.json`).

- `backs` is taken over from the follow-ups of the checkout each hour. A row is a stop whose order went back.
- At 02:50 the run makes a charge for each of them that has none.
- On Wednesday at 06:00 the open charges are debited.

## Putting a charge right

- A charge for an order that should not have gone back is `dropped` while it is `open`. One that was `collected` stays, and
  the money goes back as a row in `repayments` for the charge.
- What support already paid back is in `repayments`. A charge has one repayment at most.
- The rows of `backs` say what was taken over. They are not taken out.
