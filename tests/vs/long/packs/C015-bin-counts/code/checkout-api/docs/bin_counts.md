# Bin counts

Each night some of the bins in a hall are counted, so that every bin is counted about once in two weeks.

- `labels` has the barcodes: one for a single piece and one for a case of 6, 12 or 24, with its `units`.
- `stock` is what the shop can still sell from a bin, in pieces. An order takes its pieces off at once (a row in
  `holds`), a cancelled order puts them back, goods that are put away are added.
- In the evening the counters walk their round with a handheld. They scan the label and key how many there are. Each
  scan is a line in `counts`.
- At 01:00 the close goes over the new lines: `book` is what `stock` said before the round, `diff` is what the line differs from it, and
  the stock of the bin becomes what was counted. The pickers start at 05:00.
- `diff` is what goes to the books of the shops as a loss or a find.

## The tables

- `labels`: `code` is the barcode, `sku` the article, `units` how many pieces the barcode stands for.
- `stock`: one row for a hall, a bin and an article. `free` is in pieces. The key has all three, so the same article in
  two bins, or two articles in one bin, are rows of their own.
- `holds`: a row for the pieces one order takes from one bin. `placed_at` is when it was ordered, `picked_at` when a
  picker took it out, `cancelled_at` when the customer called it off. An empty field means it has not happened.
- `counts`: `line` is the number the handheld gives the scan, `round` the round it belongs to (a day and a hall), `qty`
  what was keyed. `book` and `diff` are empty until the close has had the line.

## What a counter does

The round of the evening is printed in the evening by the hall itself, not by a job. A counter goes bin by bin, scans what
is in front of him and keys how many. A barcode that nobody knows gives no line, only a log line, and the hall gets to
the bin with the next round. A handheld that loses the signal keeps the scan and sends it later with the same line
number, and a line that is in already is not taken a second time.

## What reads the stock

The shop site shows `free` and sells no more than that. The close hands the closed lines to the books of the shops, to
the orders to suppliers and to the figures of the halls, each of which keeps a store of its own and reads nothing back.

## Who looks at it

A hall manager reads the lines of the night before when a shop or a picker asks about a bin. He sees what was keyed,
what the close took as `book` and what it made of the difference. He does not change lines himself: what he finds wrong
goes to the team, and what a shop is owed for it is booked on the books of the shops.

## Putting a count right

- The stock of a bin is changed by what the last count of the bin got wrong. What happened to the bin since (orders,
  goods put away) stays in it, so it is added to or taken off, not set.
- The `diff` of a closed line is changed in place. What was keyed (`qty`) is what the counter did and may stay as it is.
- A change after the books took a line does not reach them by itself, so their entries have to be put right as well.
