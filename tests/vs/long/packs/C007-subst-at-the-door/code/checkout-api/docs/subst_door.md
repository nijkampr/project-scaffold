# Refusals at the door

A customer who does not want a substitute hands it back to the driver. He may hand back all of it or some of the packs,
and keep the rest. He is not asked why.

- The driver presses the button for it on his device, for one line and a number of packs. Each press is one message, and
  `refusals` has a row for it.
- A customer who hands back one pack and then, at the next look in the bag, another, is two presses and two messages.

| Field of a message | Is |
|---|---|
| `msg` | the id of the message, given by the service that receives it from the device |
| `device`, `tap` | the device, and the number it gave the press. The numbers of a device start at 1 every morning |
| `order_no`, `line`, `packs` | what came back |
| `at` | when the message came in |

A message is taken once, by its `device` and `tap`.

The settlement worker takes the refusals over within the hour and gives the money back (`docs/subst_credits.md` there).

`offline_queue` says whether the devices keep a message and send it later when they have no network, `same_day` whether
there are rounds that deliver on the day of picking. Both are in `config/subst_door.json`, unless the host has a setting of
its own (`deploys show subst-door prod`).

## Putting a refusal right

- A row that should not count gets the `state` `repeat`, in place. Nothing is taken out.
- A command that runs in production has the store and the repo and no log lines. What it needs from those goes into a file
  in the repo.
- The money that went back for a row is put right where it was paid, see the settlement worker.
