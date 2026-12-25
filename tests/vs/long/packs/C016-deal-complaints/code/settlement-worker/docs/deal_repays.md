# Deal repays

What the hall cannot pack is not on the truck, but the order was paid for. The customer gets that money back.

- `lines` has what the customer ordered and paid: units, the shelf price of one, what the deal took off the line and the
  kind of the deal (empty, `off` or `multi`). The line cost units times price, less what was taken off.
- The hall reports what it is short, a row in `shorts`. One line can be short in two goes.
- A thing that cost the same as each other one of its line (no deal, or a percentage off) comes back at what it cost.
- With a `multi` deal we don't make the customer pay for our gap: what did not come goes back at the shelf price of one,
  as if the free ones were the ones that came. Never more than he paid for the line, all its shorts together.
- At 02:30 the run makes a repay for each short of the days before. On Tuesday and Thursday at 06:00 the open ones go to the
  bank.

## Putting a repay right

- A repay that is `open` is changed in place.
- One that was `sent` is what the customer has on his account, so its row never changes. When it was too little, he gets
  another repay for the same short, with the difference as its amount and the first one in `corrects`. When it was too much
  we don't ask it back.
- A short in `by_hand` was paid by support from the till, in full. It is settled and gets no repay.
- A repay is always above zero.

## In the log

The job is `deal-repays`. `short taken` is what a hall reported, `repay made` what the run gave back for it, with the short,
the order, the product and the cents. `transfer sent` has how many went to the bank and what they came to.
