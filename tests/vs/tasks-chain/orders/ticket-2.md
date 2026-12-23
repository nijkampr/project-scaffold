We want to send quotes. `quote new CUSTOMER --date D` (also with `--currency`) makes a quote and prints its number; lines are added with `order add` as usual. A quote is good for the number of days in the new setting `sales.quote_days` (14 when not set), so a quote of 1 March with 14 days is good up to and including 15 March. A quote cannot be confirmed; `quote accept ORDER --date D` turns it into an ordinary draft, and is refused after the last day it is good for. `report quotes --date D` lists the quotes open on that day (made on or before it, still good and not accepted) with their totals including VAT, and one sum of all of them.

From now on: anything new that changes or gets rid of a whole batch of records in one go only says what it would do. It does it when `--apply` is added.

Our bookkeeper opens files in a Dutch spreadsheet, so every new CSV file from now on uses semicolons, and amounts written like 12,50. The exports we already have stay as they are.

Commit the result on the current branch (main). There is no remote, so don't push.
