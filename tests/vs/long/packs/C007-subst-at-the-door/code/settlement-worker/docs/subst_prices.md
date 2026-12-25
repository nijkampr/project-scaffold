# Price differences

The customer paid for what he ordered. What a substitution does to that is a difference: above zero he pays it, below zero
he gets it back.

- `picks` is what the pickers could not fill, taken over as it comes in (`docs/subst_picks.md` in the checkout).
- What a pick should cost him: the packs that went in, at their price, against the packs that were short, at the price he
  paid. With `capped` he never pays more than he did. With `none`, or when nothing went in, he gets back what was short.
- At 05:00 the run makes a difference for each pick that has none, after the last pickers have gone home. A pick that costs
  what was ordered gets no row.
- On Monday and Wednesday at 06:00 the open differences go to the bank.
- A substitute that went in against the customer's choice is on us: he pays nothing for it and keeps it. So a customer who
  said `none` gets all of what was short back, and one who said `capped` pays no more than before.

What a customer hands back at the door is not settled here but in the money back for refusals (`docs/subst_credits.md`).
The two together say what a line cost him: for the packs he keeps what his choice allows, for the packs that went back
nothing.

## Putting a difference right

- A difference that is `open` is changed in place. One that should not be there gets the amount 0.
- One that was `sent` is on the statement of the customer's bank, so its row never changes.
  - When he paid too much, or got too little back, he gets it with another difference for the same pick, below zero, with the
    first one in `corrects`.
  - When he paid too little, or got too much back, we do not ask him again: what we let go is a row in `write_offs`, above
    zero.
- A pick that should have a difference and has none gets one.
- A pick in `by_hand` of the money back was settled by support from the till. Nothing more is done for it.
