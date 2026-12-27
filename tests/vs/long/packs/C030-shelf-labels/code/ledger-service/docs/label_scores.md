# Radio figures

How many messages each gateway carried on a day, so that we know when a shop needs a second one. Every message counts,
also one that goes out again: it is the air time that is measured, and no money hangs on it.

- `feed` has each message as it went out.
- At 03:20 the count writes a row in `scores` for each shop and day before that has none.
- A figure that was written stays. A message that reaches `feed` after its day was counted does not change it.
