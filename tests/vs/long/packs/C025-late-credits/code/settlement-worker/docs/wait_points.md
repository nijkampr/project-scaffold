# Pickup points

An order for a pickup point is to be there inside its window. When the scan at the point is more than the grace after the
end of the window, the customer gets a credit (`config/wait_points.json`, unless the host has a setting of its own:
`deploys show wait-points prod`).

- The scanners of the points are wired to the till of the shop. A scan that cannot be sent is not taken, so `scanned` is
  the moment of the scan.
- The run of 04:20 looks at the days before. A row of `ready` earns at most one credit.

## The points

- A point is a shop or a bank of lockers where a customer collects. It has no van of its own: the round that fills it
  is one of the ordinary rounds, and the window is when the order can be collected from.
- What a customer does after that is his own affair. Collecting late in the evening earns nothing and costs nothing.

## Putting a credit right

- An `open` credit that should not be there is `dropped`, in place. A missing one is made, `open`.
