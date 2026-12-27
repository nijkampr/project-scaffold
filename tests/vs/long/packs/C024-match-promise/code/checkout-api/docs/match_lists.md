# Match lists

The price match promise: when a listed rival had what we brought for less on the delivery day, the customer gets the
difference back for each one we handed over. This module takes in the price lists that the promise is held against.

- `articles` is what we sell, with the size of our pack (`pack` in `unit`: 500 g, 6 pieces, 1000 ml). It is taken over from
  the catalogue.
- A list comes in when the rival sends it, most of them before six in the morning, and holds the prices of one day. Each
  line names one of our articles, the size of the rival's pack and the price. The listed rivals are `rivals` in
  `config/match_lists.json`, unless the host has a setting of its own (`deploys show match-lists prod`). A list of anybody
  else is left.
- `offers` is what the promise may be held against: the same article in the same size, at the price a listed rival showed.
  Whatever else a list has is not an offer.
- Every line is kept, by the number of its list. Numbers go up in the order the lists were sent.
- A line can be put off: `off` then says why (the desk does that when a rival takes a price back by phone). An offer that
  is off counts for nothing.
- The other modules that need the offers take new rows over each hour. A change to a row they have is not taken over: what
  is put right here is put right there too.

## A list as it comes in

A rival sends one message for a list: its number, his name, the day the prices are of, and a line for each article with the
size of his pack and the price in cents. The sizes are in the unit of `articles`, so 500 stands for 500 g where our pack is
weighed and for 500 ml where it is poured. Every line taken is in the log with all of that. A list that comes a second time
adds nothing: a line is known by the number of its list and its article.

## Putting an offer right

A line that was taken as an offer and is none keeps its row, with the reason in `off`.
