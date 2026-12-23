Customers want to book ahead. `reserve add CUSTOMER TOOL --from D --days N` books a tool and prints the number of the reservation. A tool can't be reserved for days on which it is already reserved, or rented out (up to and including its due day). `reserve cancel NUMBER` lets one go. `rental out` is refused when its days overlap a reservation of somebody else; the customer who reserved it can take it, and that uses up the reservation. Nobody who is blocked can reserve.

From now on everything new that shows a date, on screen or in a file, writes it as day-month-year, like 05-03-2026. What you type stays as it is, and so does what we have now. The full export of our data (`export json` and `export csv`) is not part of this: it keeps dates the way they are stored.

Commit the result on the current branch (main). There is no remote, so don't push.
