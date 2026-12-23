Which tools earn their place? `report use --from D --to D` shows per tool that we still rent out: the code, the number of days it was out in that period, what share of the days of the period that is (in whole percent, rounded down), and the day it last went out, or `never`. A day counts when the tool was out on it, the day it went out and the day it came back both included; one that is still out counts up to the last day of the period. With `--file FILE` the same rows also go to that file as CSV.

Commit the result on the current branch (main). There is no remote, so don't push.
