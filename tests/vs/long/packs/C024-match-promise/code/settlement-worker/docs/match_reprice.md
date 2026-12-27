# Match reprice

Where a rival we follow was cheaper yesterday, the buyers get its price as a proposal for ours.

- `offers` has the lines of the rivals we follow and of those we are about to, taken over from the match lists, every list.
- At 04:00 the run takes what the followed rivals (`follow` in `config/match_reprice.json`, unless the host has a setting of
  its own) charged the day before, the cheapest of them for each article, and proposes it when it is under our price on the
  shelf. What a rival charged is what the newest of its lists of the day says about that article.
- A proposal of a day is made once.
- A buyer decides. Nothing changes a price by itself.

## Who reads it

The buyers look at the proposals in the morning, before they set the prices of the week. A proposal is about one article on
one day, and says what a followed rival charged, not who it was.
