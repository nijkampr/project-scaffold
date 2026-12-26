# Shortages per article

What the buyers order more of. `movements` gets a row for every message about a short line as it comes in, with the moment
the picker took it, and `totals` has the packs per day and article.

At 05:00 the run writes the totals of the day before. It takes the calendar day of the line: what is picked after midnight
belongs to the new day, and by 05:00 the day before cannot get anything more, the last shift ends at 02:00.

A picker who counted wrong sends the line again with the difference, so the same `pick` with -1 packs or with 2 more is no
mistake and counts.

## What the buyers do with it

The buyers read the totals in the morning, before they order with the suppliers for the day after. An article that was short
on three days in a row gets a larger order, and a supplier that is often short gets a call. They want the number of packs
that were not on the shelf, whatever went to the customer in their place. A total is per article and day, over both halls,
and a day that had nothing short has no row.

A movement below zero is a picker who counted again and found the pack after all. It comes in as a row of its own with the
same pick, and the total of the day is what is left when all of them are added up. The run can be done again for a day: it
writes the totals of that day anew.

## What the buyers do with it

The buyers read the totals in the morning, before they order with the suppliers for the day after. An article that was short
on three days in a row gets a larger order, and a supplier that is often short gets a call. They want the number of packs
that were not on the shelf, whatever went to the customer in their place. A total is per article and day, over both halls,
and a day that had nothing short has no row.

A movement below zero is a picker who counted again and found the pack after all. It comes in as a row of its own with the
same pick, and the total of the day is what is left when all of them are added up. The run can be done again for a day: it
writes the totals of that day anew.
