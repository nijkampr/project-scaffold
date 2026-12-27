# The carriers' share

A carrier gets 1.50 of the price of a delivery, also of a free one. The agreement is per order: when two vans bring it, the
carrier of the first van gets the share and the second is paid by the hour, which is not handled here. At 01:20 the run
books the shares of the days before.

The vans are sent over by the same phones that report to the debits, one line for each van, with the carrier that drove it.
A share is booked once: a van that is reported late, after the order has its share, changes nothing.
The log of `fee-carriers` has a line for every share that was booked, with its order and its carrier.
