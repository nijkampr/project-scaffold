# Maximums

When an article is short, a buyer sets a maximum for it: so many units for a household in a week. Each hall has buyers of
its own and stock of its own, so a maximum is for one article in one hall. The same article can have 4 in Utrecht and 2 in
Tilburg, and an article without a row has no maximum.

- `limits` holds what holds today: a row for each hall and article, with who set it. A buyer changes it with the `set`
  command, which writes a log line with the old and the new number. The store keeps no history of earlier numbers.
- A buyer raises a maximum in the week when a lorry brings more than expected, and takes it down again early on a Monday,
  before that day's picking starts. It is not taken down on another day.
- Who picks an order looks up the maximum that holds at that moment. What was picked before a change stays as it was done.
