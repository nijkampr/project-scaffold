# Money that came in for cards

At 03:20 the run adds up, for each day that is over and each seller, what was paid for the cards sold that day
(`paid_cents` of the sales). This is the money that went into the till or onto our account, and finance holds it against the
bank statements. It is not what the cards are worth: a card can cost less than its face, and a payment can fail. What we owe
on cards is in the books (`docs/gift_books.md`).

## Reading a day

- A day on which a seller sold no card has no row.
- A row is not worked out again. What is written stays, because finance has reported it.
- Money that was put on a card later is not in these figures: it is not a sale. Those rows are in `loads` of checkout-api.
- To check a day, add up `paid_cents` in the sales of that day and seller. The two are meant to be the same to the cent.
