# Rates

The base price of a parcel in cents comes from the table in `src/parcel/rates.py`, by weight band and zone. A weight on the edge of a band belongs to that band (500 g is in the first band).

| Up to (g) | Zone 1 | Zone 2 | Zone 3 | Zone 4 |
|---|---|---|---|---|
| 500 | 450 | 520 | 650 | 850 |
| 1000 | 520 | 600 | 760 | 990 |
| 2000 | 650 | 760 | 960 | 1250 |
| 5000 | 850 | 990 | 1250 | 1650 |
| 10000 | 1250 | 1450 | 1850 | 2450 |
| 20000 | 1850 | 2150 | 2750 | 3650 |

**Express.** Adds 15 percent of the base price, rounded half up (see `rules.md`).

**Minimum charge.** A parcel never costs less than `MIN_CHARGE_CENTS` (400).
