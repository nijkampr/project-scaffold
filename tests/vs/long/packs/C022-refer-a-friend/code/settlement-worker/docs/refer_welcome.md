# The box for the one who invited

After the friend's first delivery the one who invited gets a box of waffles with their next order. At 02:55 the run notes
who is due one (`gifts`), one for an invitation that is `open`, and the depot packs it.

- The run works the way the night run of the credit does: it looks for what is new since the run before. No delivery
  is left out: one that the shop hears of late gets its box too.
- `depots` in `config/refer_welcome.json` says which depots pack boxes, unless the host has a setting of its own (`deploys
  show refer-welcome prod`).
- A box that was noted is not taken back.
