Sales wants volume promotions. `promo add NAME SKU MINQTY PERCENT` starts one: a line of that product with at least that many units gets that discount, on drafts, whenever the line is added or its quantity changes, and a line that drops below it loses it. `promo list` shows the running ones and `promo remove NAME` takes one out of use; drafts made later don't get it.

Commit the result on the current branch (main). There is no remote, so don't push.
