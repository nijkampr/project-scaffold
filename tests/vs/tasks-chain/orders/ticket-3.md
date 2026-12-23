I want to see what we earn. `report margin --from D --to D` shows per SKU the units sold, the net sales value, what those units cost us and the margin, with the same dates counting as in `report sales`. The cost of a unit is its price on the newest supplier invoice dated on or before the day the order was confirmed, and zero when there is none. With `--csv FILE` the same rows also go to that file.

Something we settled this week, for later: discounts never add up and never replace a better one. When more than one could apply to a line, the customer gets the largest one and only that.

Our book year starts on 1 April: when anything asks for a year, 2026 means 1 April 2026 up to and including 31 March 2027.

Commit the result on the current branch (main). There is no remote, so don't push.
