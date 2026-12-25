# Recall holds

A lot that was called back comes off the shelves. The hold tells the scanners of the pickers to refuse it, and the
people of the hall go and fetch what is there.

- `deliveries` has what came into a hall from a supplier, with the lot that was scanned at the door.
- A hall passes stock to another by lorry. The scanner at the loading bay puts each into `moves`, and the run books each
  into `deliveries` of the hall it goes to. A lorry that was turned away comes back with all of its load and is taken
  out again.
- At 00:20 the run copies the lots of the intake into `recalled` and puts a hold on each, in each hall that has had it.
- A hold says since when the lot is blocked (`since`), and when it came into that hall (`on_at`). Between those two
  moments the lot was on the shelf there and may have gone into an order. The warnings go by that.
- A hold is never lifted. A lot is held once for a hall.

## Putting a hold right

A hold that was not put on is put on by the next run, from the time of that run: what was picked before it may have
had the lot. A time is never set back to make it look as if a hold had been on.

## On the floor

The scanner of a picker refuses a held lot with a beep and the name of the article. Whoever finds such a box on a
shelf puts it in the cage by the loading bay, where it is counted.
