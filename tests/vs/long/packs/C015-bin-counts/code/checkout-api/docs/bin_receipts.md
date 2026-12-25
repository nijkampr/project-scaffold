# Goods in

The goods of a supplier are scanned as they come off the truck, the way the handhelds of the counters do it: the label,
and how many there are. `labels` has the barcodes, one for a piece and one for a case, with its `units`. `pieces` in
`receipts` and in `shelf` is what goes into the bin, in pieces. The staff open each case and key what is in it.

- At 05:00 what was scanned before that day is added to its bin in `shelf`. Until then a bin shows what it had.

## The tables

- `receipts`: one row for a scan at the dock. `id` is the number of the handheld, `put` says whether the row has been
  added to its bin.
- `shelf`: what has been put away in a bin since the store began, by hall, bin and article.

## A truck

A truck is unloaded onto the dock of its hall. Whoever unloads scans one article at a time and keys the number, and the
pallet is driven to the bin that the list of the truck names. A scan of a barcode that nobody knows is logged and gives
no row, and the pallet stays on the dock until buying has said what it is. A scan that is sent twice is taken once.
Nothing here says anything about what the supplier was asked for: that is between buying and the supplier.

## When a bin and the list disagree

A pallet that ends up in another bin than the list names is scanned where it stands, so the row says where the goods
are and not where they were meant to go. Pieces that arrive broken are not keyed. They go back with the driver, and
buying settles them with the supplier from the delivery note, outside of this store.
