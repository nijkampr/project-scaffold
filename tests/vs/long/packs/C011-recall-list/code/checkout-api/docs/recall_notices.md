# Recall warnings

Everybody who may have got a lot that was called back hears it from us, and only they do.

- `orders`, `lines` and `picks` come from the shop and the scanners. An order has what was asked for in `lines`, what
  went into the box in `picks`: an order that was called off has no pick, and one can be picked in two goes.
- An order may have got a lot when the article was picked for it, in that hall, while the lot was on the shelf there:
  from `on_at` of the hold and before `since`.
- At 00:30 the run makes a warning for each such order that has none yet for that recall. One order gets one warning
  for a recall, whatever the number of packs, goes or lots.
- At 12:00 the open warnings go out.

## Putting a warning right

- A warning for an order that never had the goods, and is still `open`, gets the state `withdrawn`.
- One that was `sent` has been read, so its row never changes. The customer gets a second one that says all is well:
  `kind` is `clear`, `corrects` names the first, and it goes out with the others.
- A warning that is missing is made by the run. Nothing is deleted.
