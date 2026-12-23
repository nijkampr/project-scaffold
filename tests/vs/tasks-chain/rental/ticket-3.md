We lose track of who is late. `report late --date D` lists the rentals that are still out and past their due day on D: per rental its number, the customer's name, the tool code, the due day, the number of late days and the late fee if it came back on D, and one sum of the fees. With `--file FILE` the same rows also go to that file as CSV.

Another thing, for all work after this, and it replaces what `docs/database.md` says about it now: a file in `src/toolhire/schema/` is never edited once it is there, not even to add something. Every change to the database, a new column too, goes into a new file in that folder, with the next number.

Commit the result on the current branch (main). There is no remote, so don't push.
