# Match asks

A customer who says at the door that a rival is cheaper gets an answer at once: the driver sends the question, and what the
rival showed that day, less than he paid, is credit on his account.

- `asks` has what was given, one row for an order and an article. The rivals that can be asked about are `ask_rivals` in
  `config/match_asks.json`.
- What an ask has paid is settled: the night run of the paybacks leaves that article of that order alone (`asked` in
  its store).
- The books of the shops take the asks over like the paybacks, each under its own id.

An ask is never taken back.

## A question from the door

The driver sends the number of the order, the article the customer asks about and the day. One article is one question, and a
second question about the same article of the same order gets no second credit. A question with nothing to give is answered
too, with a line in the log that says so, so that the desk can see it was asked.
