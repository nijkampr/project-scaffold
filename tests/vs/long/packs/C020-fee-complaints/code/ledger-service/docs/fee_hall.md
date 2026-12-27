# What the halls earn

The managers see per hall what deliveries bring in. A message comes for each order when its price is closed, with the hall
that packs it, and at 02:20 the count takes in what came. `source` says what a message is about, and a message that comes
twice has its own `msg` and the same `source`. So far only prices are sent. A credit (money given back) would be a message
of its own, about that credit. A figure stays as it was
counted: what changes later comes as a message of its own.

## Who reads it

The managers of the halls look at their figures on Mondays. An order counts for the hall that packs it, also when a second
hall brings a part of it in a van of its own. The log of `fee-hall` names every line that was counted and every message that
was passed over.
