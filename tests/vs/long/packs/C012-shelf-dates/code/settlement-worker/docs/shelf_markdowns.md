# Marking down

A lot that is close to its date goes cheaper in the shop, so that it is sold and not thrown out.

- `stock` has the lots of the halls, `marks` the ones that went cheaper and from which day.
- At 05:00 the run marks each lot whose date is at most `days` off (`config/shelf_markdowns.json`), today included.
  The shop sells it `percent` below the list price from then on.
- A mark says something about a lot that is still on the shelves. It does not change a line that was already ordered:
  whether a line was sold marked down is on the line, from the price the customer saw
  (`docs/shelf_promise.md` in the checkout repo).
