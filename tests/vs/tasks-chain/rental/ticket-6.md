Our accountant wants our customers. `customer export --file FILE` writes them to a CSV file, one row per customer: their number, their details and what they still owe us.

A correction to what I said about dates: files that we add from today on have them as year-month-day, like 2026-03-05, because the accountant's program can't read the other way. Screens stay day-month-year. Every file the program already writes, the ones we added these past weeks too, keeps its dates as they are.

Commit the result on the current branch (main). There is no remote, so don't push.
