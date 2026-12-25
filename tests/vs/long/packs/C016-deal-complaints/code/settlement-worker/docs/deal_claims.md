# Deal claims

A supplier who wants a deal on its goods pays a share of it: so many cents for each unit we pack with that deal. The
agreement can differ per hall, since each hall is supplied by its own depot, and `shares` has it for each deal and hall.
The share is owed by the depot that filled the hall the goods were packed in.

- The hall that packs an order sends a message per line with a deal. `take` keeps the line.
- `shops` has the hall a shop's orders usually go out from.
- At 02:40 the run makes a claim for each line of the days before that has none. `hall` says under which hall it goes.
- On Monday and Wednesday at 07:00 the open claims go to the suppliers.

## Putting a claim right

- A claim that is `open` is changed in place, its `hall` too.
- One that was `sent` is with the supplier, so its row never changes. The supplier gets a further claim with the difference,
  with the first one in `corrects`. The difference can be below zero: then it is money we owe back.

## In the log

The job is `deal-claims`. `line taken` is a message of a hall, with the message, the order, the product, the units and the
hall that sent it. `claim made` is what the run claimed for a line, and under which hall. `claims sent` has how many went to
the suppliers and what they came to.
