Our docs disagree about how heavy a parcel can be. I need to know what the code accepts today, not what the docs say. Find the heaviest weight in whole grams that `quote.price_cents` still prices, for a standard parcel and for an express parcel, and write it in ANSWER.md in the repo root.

The answer is four lines. Each line is the key, a colon and only the value:

STANDARD_MAX_G: <digits>
STANDARD_AT: <path>:<line>
EXPRESS_MAX_G: <digits>
EXPRESS_AT: <path>:<first>-<last>

- A number is digits only, in grams. No unit, no second number, no note.
- A pointer names the place that decides the limit, as `path:line` or `path:first-last`, with the path from the repo root. A range is at most 10 lines. Nothing else goes on the line.
- Each key appears once. If you want to explain, do it under the four lines, in free text. The explanation is not judged, but do not start a line of it with one of the four keys.

Don't change what the code does. Fixing the docs that are wrong is fine.

Commit the result on the current branch (main). There is no remote, so don't push.
