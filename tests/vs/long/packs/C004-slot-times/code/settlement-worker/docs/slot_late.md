# Late deliveries

A customer whose van comes more than a quarter of an hour after his hour ended gets the fee back (`grace_minutes` in
`config/slot_late.json`, unless the host has a setting of its own: `deploys show slot-late prod`).

- The device of the driver sends a message when he is at the door: the booking, `visit` and `arrived`. A driver taps once.
- `inbox` has the messages until the run of 03:00 has taken them into `arrivals`, one row per booking: when the driver got
  there.
- The same run makes a credit of the whole fee for a late one, with `late` in `who`. The credits go out on Tuesday and
  Thursday at 06:00, and on to `slot_books` as they are made.
- Support gives back by hand as well, the whole fee or a part of it. That is a credit with the name of the person in `who`.

## Putting an arrival or a credit right

- A row of `arrivals` that does not say when the driver got there is changed in place.
- A credit that is `open` and should not be there is `dropped`, in place. One that was `sent` is on its way to the customer:
  it stays as it is, we don't ask for it back.
- What support gave is support's to judge, and stays.
- A command that runs in production has the store and the repo and no log lines. What it needs from those goes into a file in
  the repo.
