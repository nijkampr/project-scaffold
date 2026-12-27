# The letter about deposit

Once a week a customer reads what deposit went to his bank account, so that he finds the line on his bank statement back.

- `payouts` is taken over from the payouts, with the state they are in.
- At 05:00 the run writes a letter for each customer and week, Monday to Sunday, that is over and has none.
- It lists the transfers, the payouts that are `sent`. A customer who has his money at once has been told so on his phone at
  that moment, so those are left out of the letter on purpose.

A letter that was written is never changed.
