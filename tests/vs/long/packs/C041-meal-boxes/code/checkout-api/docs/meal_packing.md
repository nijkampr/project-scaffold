# Meal boxes: packing

The hall packs a box in the morning of the day it goes out. The evening before, at 20:00, a job writes the pick list:
for every order of the next day one row in `picks` per ingredient, and one row in `moves` that takes those packs off the
stock. The stock of an ingredient is the sum of its `moves`.

- `recipe` has the lines of a box, from the menu: the ingredient, how many packs, and the days the line holds, from
  `from_day` up to and not including `until_day`. The lines are written for two; for four every line is taken twice.
- The picker scans each pack that goes into the box. The scans are written in the log of the hall system
  (`scanned order=... sku=... packs=...`). The store keeps the list and not the scans, so what left the shelf is what was
  scanned, and a line of the list that was not scanned did not leave it.
- When there is nothing on the shelf the handheld sends `missing`. The packs go back with a move and the order is in
  `missing`. The customer gets money back for it (see the credits).
- A count (`why` is `count`) books the difference between the shelf and the system. Whatever was off before it is settled
  by it: nothing from before a count is given back again.
- The hall gets deliveries on Monday and Thursday (`why` is `delivery`).

## Putting the stock right

A wrong line of a pick list that was never scanned goes back to the stock with a move of its own (`why` is `put-right`,
`ref` is the order). What was scanned left the shelf, also when the box did not need it, and stays. The rows of `picks`
are what the picker was asked, and stay as they are once the day has been packed.
