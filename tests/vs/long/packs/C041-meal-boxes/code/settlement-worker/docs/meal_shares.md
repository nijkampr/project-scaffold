# Meal boxes: supplier shares

A supplier is owed for what of his goes into a box: for every ingredient of the recipe that holds on the day of delivery,
the packs times what we pay him for a pack (`cost_cents`, not what the shelf asks). The shares of a day are made at 21:00
the evening before, so the suppliers know in time.

- `recipe` is our own copy of the lines of the menu, so the job needs no other service at night. The menu sends a line
  when it is new and again when it changes. A line holds from `from_day` up to and not including `until_day`.
- A box for four takes the lines for two twice.
- An article without a supplier is bought outright from the grower: no share is made for it.
- `shares` has one row per order and ingredient. The books take each row over as it is made.

## Putting a share right

A row of `shares` is never changed or removed: the books have it. What was wrong is put right with a new row of the kind
`correction`, with the difference as its amount (below zero when the supplier was given too much) and the row it is about
in `corrects`. When the copy of the recipes is what was wrong, the copy is put right as well, or the next run makes the
same mistake. The books take a new row over by the feed in the night after, so a correction is not booked a second time.
