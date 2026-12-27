# Deliveries of the night

At 03:30 the count notes how many deliveries came in since the count before, by depot (`totals`). The depots are paid for
their packing on it.

- A delivery is counted on the day it comes in, not the day it was handed over. The numbers (`seq`) are given as the messages
  come in, so a message that is late has a higher one and is counted when it comes.
