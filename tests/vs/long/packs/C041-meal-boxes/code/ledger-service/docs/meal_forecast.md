# Meal boxes: forecast

At 23:00 the job writes what the meal boxes of the next three days will take of each ingredient, in packs. The buyers order
from `forecast`. It counts what the hall will pick for the orders that are in (see the packing), so the two agree.

- `recipe` has the lines of the menu, `orders` what customers ordered. A cancelled order takes nothing.
- A run writes its days again. The rows of days that are gone are what was bought for and stay as they are.
