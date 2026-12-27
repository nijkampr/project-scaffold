# Claims from the return organisation

The return organisation pays us back the deposit on every bottle and can we hand in to it, and it goes by what the depots
counted.

- `counts` is what `deposit-depot` took in, taken over as it comes in. It has its own copy, so a count that is changed at
  the depot later does not change here by itself.
- At 02:30 the run makes a claim for each day before and kind that has none.
- On Tuesday and Friday at 12:00 the open claims go out.

## Putting a claim right

- A claim that is `open` is changed in place.
- One that was `sent` stays as it is. What was too little is claimed with another claim for the same day and kind, with the
  difference as its amount and the first one in `corrects`.
- Put the copy of the counts right as well.

## The figures

- A claim is for one day and one kind: the sum of what the depots counted that day, times the amount of the settings.
- The return organisation checks a claim against what its own weighbridge saw of the month, and writes back when the two
  are far apart. It pays by the claim, so what was never claimed is never paid.
- The log of the service has a line for each claim it makes and one for each time claims go out.
