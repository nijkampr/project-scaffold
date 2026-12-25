# Money back for refusals

A customer who hands a substitute back at the door gets back what he pays for those packs. He is owed that whatever he
said at the checkout, and whether the pack was dearer or cheaper than what he ordered.

- `refusals` is what the doors send (`docs/subst_door.md` in the checkout), `picks` what the pickers could not fill, and
  `differences` what the price run made of them (`docs/subst_prices.md`). All three are copies, taken over each hour.
- What he pays for one substitute pack: its price with `any`. With `capped` its price or, when that is less, what he paid for
  the short packs divided over the packs that went in. With `none` nothing.
- At 21:00 the run makes a credit for each refusal that has none.
- On Monday and Wednesday at 06:00 the open credits go to the bank.
- Support sometimes gives money from the till to somebody who cannot wait. That is a row in `by_hand` for the pick, and the
  pick is settled.

## Putting a credit right

- A credit that is `open` is changed in place. One that should not be there gets the `state` `dropped`.
- One that was `sent` is what the customer has on his account, so its row never changes. When it was too little he gets
  another credit for the same refusal, with the difference as its amount and the first one in `corrects`. When it was too
  much we do not ask it back: the difference is a row in `write_offs`.
- A credit is always above zero.
