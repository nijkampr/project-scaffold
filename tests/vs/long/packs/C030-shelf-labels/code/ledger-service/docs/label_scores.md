# Radio figures

How many messages each gateway carried on a day, so that we know when a shop needs a second one. Every message counts,
also one that goes out again: it is the air time that is measured, and no money hangs on it.

- `feed` has each message as it went out.
- At 03:20 the count writes a row in `scores` for each shop and day before that has none.
- A figure that was written stays. A message that reaches `feed` after its day was counted does not change it.

## The gateways and the tags

One gateway hangs in each shop, near the office. It talks to the tags over the radio and to us over the network. The tags
themselves do nothing but hold what they were told and answer when spoken to.

### Stations

A large shop has one station for the whole floor. A wall of fridges or a full roll cage takes away much of the signal, so a
message to a tag behind one may take longer. The gateway keeps trying for a short while before it gives its answer.

- `station report` lines come every five minutes for each shop: the tags the station knows, those in reach, and those with a
  low battery.
- `station slow to answer` is a warning, not a fault. It names the shop and how many seconds the station took.
- A tag that drops out of reach for one report and is back in the next needs nothing. One that stays away for a day is
  looked at by the shop.

### Batteries

A tag runs on a coin cell. Each time it is written it spends a little of it, and listening for the gateway spends the rest.
A cell lasts about five years in a shop with few price changes, and less at the freezers, where the cold lowers what the
cell can give.

- A low battery is reported long before the tag stops. The shop changes the cell on its Monday round.
- A tag with a flat cell keeps what it showed last, since the display needs no power to hold a picture. The station then
  counts it as out of reach.
- After a new cell the tag reports in by itself within a quarter of an hour. Nobody has to send anything.

### Vendors

Lumo and pricecast build their gateways differently: lumo answers once, when it is done with a tag, and pricecast answers
in two steps (`docs/label_batches.md` in the settlement worker). Both report their stations in the same way, so the figures of all shops can be read
side by side. A shop changes vendor only as a whole.

### When a shop calls

1. Look at the station report of the last hour: tags in reach against tags known.
2. A few out of reach and no warnings: ask the shop to walk the aisle and look for a cage or a new display stand.
3. Many out of reach and slow answers: the station needs its power cycled. The shop can do that; the plug is behind the
   office door.
4. A shop without any station report for ten minutes has lost its network. That is for the network desk.

### New tags and moved shelves

A shop keeps a small box of spare tags in the office. A spare is paired with the gateway by holding it against the
station until its light turns green, and it takes a minute before it shows in the station report. A tag that moves to
another shelf is paired again with the goods it now stands by, with the handheld scanner: scan the tag, then the goods.

- A tag that was dropped and has a cracked display goes into the return bag for the supplier, with its cell taken out.
- A tag that is in the count of known tags and nowhere on the floor is usually in that bag, or in a drawer. Unpair it, or
  it stays in the figures as out of reach for good.
- Around a remodel a shop may be far below its usual figure for some days. Write the dates in the station's log book, so
  that nobody goes looking for a fault that is a builder's ladder.

### What the figures are for

We read the day counts once a month, to see which shops come near what one gateway can carry in a night. A shop that
stays high for two months gets a second station. The figures are a count of air time and say nothing about whether a tag
showed what it was sent, which is what the gateway's answers in `sends` are for.
