# Pricing

A rental has a number of days, counting the day it goes out. Seven days cost the week rate. Days beyond whole weeks cost the day rate each,
never more than one more week rate. The price is worked out when the tool goes out and kept with the rental.

## Late fee

A tool that comes back after its due day pays the day rate times `late.percent` for each day late, rounded half up. Closed days are not
counted. Up to `late.grace_days` days late costs nothing; beyond that, all late days are counted.
