# Shelf or bin

- `scans` is the copy of what the hall scanned, `reasons` the copy of the hand-backs,
  as they came: it is not changed afterwards.
- At 23:30 the sort gives each scan a move: `writeoff` when it was handed over as `damaged` or `faulty`, `restock`
  otherwise.
- A scan for which no driver has said anything waits five days for word, a handheld may still send. After that it is a
  delivery that did not happen.
- A move is never changed or removed. What turns out wrong is put right with more moves: one of kind `restock` with the
  number below zero takes it off the shelf again, one of kind `writeoff` puts it in the bin.
