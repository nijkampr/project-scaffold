# Recall write-offs

What a hall takes off its shelves cannot be sold, and finance wants it on paper.

- `counts` is what the people of a hall scanned as they took it off: a `qty` and the `unit` their handheld counts in.
- `articles` has the cost price of a pack today and how many packs go in a case.
- At 03:00 the run books an entry for each count from before that day that has none: the packs and what they cost us.

## Putting an entry right

An entry is never changed and never removed: finance may have taken it over already. A wrong one gets a correction, a
new entry for the same count with the difference in packs and money, and the first one in `corrects`. It is at the
price of the first entry, whatever the price of the article is today.
