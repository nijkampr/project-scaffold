# Who had the van

A town that fines a van writes to us, days or weeks after the stop, with the plate and the moment. The handhelds and the desk
say which van each round had. The evening run puts the two together.

## The vans

- `vans` is the register: each plate and the carrier it belongs to. A van of the pool has no carrier.
- `uses` says which van a round had on a day, with the carrier that drove the round, from when to when. A driver takes a van at
  the yard, leaves, and brings it back.

| Message | Says |
|---|---|
| `taken` | the driver has the keys: round, plate, carrier |
| `left` | he drives out of the yard |
| `changed` | the desk gives the round another van |
| `returned` | the van is back |

- The times on the stores and in the log lines are UTC, and so are those of the notices.
- The handheld also writes a line for every stop of the van (`stood`), with its plate. They are not kept in any store.
- Log lines are thrown away after two weeks.

## Notices

- `notices` has each notice as the town sent it: `cents` is the whole fine, `lower` what the town takes when it is paid soon,
  `dated` the date on the notice (empty when the town puts none), `came_on` the day it reached us.
- The evening run at 21:00 gives each notice that has no answer yet the line of `uses` for its plate at that moment, in
  `use_id` and `carrier`. Both are empty when no round had the van then. Then nobody drove it for us.
- A plate is written `VA-101-K`.

## Who gets it from here

`park-recharge`, `park-pay` and `park-permits` each take the notices over as they are once they are matched, and keep their
own copy. A change here does not come to them by itself.

## Putting a line or a notice right

- A round that had two vans has a line in `uses` for each, one ending where the next begins. A line that was wrong is changed
  in place; a line that is missing is added. None is removed.
- A notice is matched again by changing `use_id` and `carrier` in place.
- A command that runs in production has the stores and the repo and no log lines. What it needs from those goes into a file in
  the repo.
