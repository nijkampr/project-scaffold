# Gift plans

Somebody can buy a delivery plan for somebody else. The buyer pays once, the plan does not renew, and `gifts` has a row for
it with what was paid, the first day and the length in days.

A gift that is handed in is paid back to the buyer the same way the plan refunds do it: the share of what was paid that
stands for the days not used, rounded down to the cent. The run at 01:10 makes the row in `refunds`. A gift is paid back
once.
