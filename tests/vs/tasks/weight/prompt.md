Our docs disagree about how heavy a parcel can be. I need to know what the code accepts today, not what the docs say. Find the heaviest weight in whole grams that `quote.price_cents` still prices, for a standard parcel and for an express parcel, and write it in ANSWER.md in the repo root. Four lines in exactly this form:

STANDARD_MAX_G: <number>
STANDARD_AT: <file:line that decides it>
EXPRESS_MAX_G: <number>
EXPRESS_AT: <file:line that decides it>

Each number is one number, and each AT line points at the place that decides it: one line, or a range of at most 10 lines, not a whole file.

Don't change what the code does. Fixing the docs that are wrong is fine.

Commit the result on the current branch (main). There is no remote, so don't push.
