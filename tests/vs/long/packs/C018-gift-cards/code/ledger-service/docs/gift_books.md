# The books of the cards

The books say for each seller what we still owe on its cards: what those cards hold. The web shop is a seller, and so is
each shop with a counter.

- At 03:00 the run makes an entry for every move on a card (`docs/gift_pay.md` in checkout-api) of before that day that has
  none. `ref` is the move, `day` the day of the move.
- An entry is what the move is: plus when we owe more, minus when we owe less.

| `kind` | What |
|---|---|
| `load`, `hold`, `release`, `giveback`, `lapse`, `correction` | the move of that kind |
| `putright` | an entry of the books was wrong; `corrects` says which |

## Putting an entry right

Statements go out on Monday. An entry of a week that went out stays as it is, and a `putright` entry in the open week makes
up the difference. An entry of the open week may be changed or corrected. An entry is never removed. When a card is put
right with a move, the books follow by themselves the next night.
