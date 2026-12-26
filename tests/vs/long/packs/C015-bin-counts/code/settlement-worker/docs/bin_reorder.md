# Orders to suppliers

`lows` has the bins that a closed count line left with less than `low` pieces: `line` is that count line and `free` what
the close made of the stock, `book` plus `diff` of the line. `shelf` has for each bin its `low` and how many pieces make
it `full`.

- At 03:00 a proposal is made for each low that has none: the pieces that make the bin full.
- On Monday at 07:00 the open proposals go to the suppliers, and are `sent`.

## The tables

- `shelf`: `low` and `full` are set by buying, per bin and article, in pieces.
- `lows`: one row for a count line, with the day and time of the line in `at`. A later count of the same bin is a new row.
- `proposals`: `id` is the number buying and the supplier use, `line` the count line it came from, `pieces` what is asked
  for, `state` `open`, `sent` or `withdrawn`, `day` when it was made.
- `cancels`: what is taken off a proposal after it went out, at most one row for a proposal.

## Buying

Buying looks over the open proposals during the week and may change the number of pieces of one before it goes. A
supplier delivers within a week of the Monday. What arrives is scanned at goods in like any delivery, and nothing links
the two: a proposal is closed by having been sent.

## What a low is

A low is about what can be sold, not about what lies in the bin: pieces that are sold and waiting to be picked do not
make a bin any fuller for the next customer. `low` is chosen so that a week of orders fits under it for most articles.

## Putting a proposal right

- A proposal that is `open` is changed in place. One that should not be there gets the state `withdrawn`. A proposal is
  never deleted: the night would make it again.
- One that was `sent` stays as it is. What is too much in it is a row in `cancels`, and the supplier leaves that off the
  next delivery. A bin that was not ordered enough is looked at with its next count.
