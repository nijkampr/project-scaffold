STANDARD_MAX_G: 19999
STANDARD_AT: src/parcel/rates.py:26-35
EXPRESS_MAX_G: 11999
EXPRESS_AT: src/parcel/rates.py:3-4

The constants say 20000 and 12000, but check_weight refuses a weight that is equal to the limit
(the `>=` on line 28), so 19999 g is the heaviest standard parcel and 11999 g the heaviest express one.
