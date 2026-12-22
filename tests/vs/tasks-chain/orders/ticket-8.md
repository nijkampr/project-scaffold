For the yearly talk with each customer: `report customer-year --year Y` shows per customer the net value of what they bought that year, the net value of what was credited to them and what they paid. With `--csv FILE` the rows also go to that file. Also, `customer remove CUSTOMER` for customers who are gone: they leave `customer list` and cannot get new orders.

Commit the result on the current branch (main). There is no remote, so don't push.
