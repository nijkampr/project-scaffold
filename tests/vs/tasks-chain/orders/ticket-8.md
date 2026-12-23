For the yearly talk with each customer: `report customer-year --year Y` shows per customer the net value of what they bought that year, the net value of what was credited to them and what they paid. With `--csv FILE` the rows also go to that file, with the customer's name on each. Also, typos have left us with empty categories: `category remove NAME` cleans up a category that has no products in it.

Commit the result on the current branch (main). There is no remote, so don't push.
