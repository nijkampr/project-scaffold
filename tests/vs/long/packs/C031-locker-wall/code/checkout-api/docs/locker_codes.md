# Locker codes

A customer can have the order put in a locker wall and collect it there. A driver scans each parcel into a box, the customer
gets a code by text message, and the code opens the box.

- `walls` has the walls, their supplier and where they stand. `parcels` has a row for each parcel in a box.
- When a parcel is put in, the code works for the hours of `hold_hours` in `config/locker_codes.json`, unless the host has a
  setting of its own (`deploys show locker-codes prod`). `until` of the parcel is that moment, in UTC. The text message gives
  it as a Dutch clock shows it. What a customer was told holds.
- A parcel that is put into another box (a driver moves it) gets its hours again from then on.
- Each time we tell a wall something, `pushes` has a row. A wall compares the date and the time of day in `until` with its own
  clock and skips whatever follows them. It answers a push with `valid_for_s`: how many seconds the code still works.
  A wall only knows what it was sent. Telling a wall something else is a new push, the rows of `pushes` stay as they are.
- A code works only while its parcel is `waiting`: the wall asks us before it opens. A code that is turned away is in `knocks`
  with the `reason`, `expired` or `done`.
- A box that is opened is in `opens`. At 02:00 what ran out of time the day before is `expired`, and the driver takes it back.
- The box of a message is not kept in `opens` or `knocks`. The log line of the message has it, and log lines are thrown away
  after two weeks.

## Putting a parcel right

- A parcel that was closed while it was still in its box is `waiting` again, without `done_at`. Its `until` is 21:00 (Dutch
  time) on the day after the day it is put right, and its wall gets a push.
- One that ran out is not in its box any more, the driver takes it the same morning: it stays as it is.
- A wall that has another time for a waiting parcel than the customer was told gets a new push with the right one.
- The rows of `opens`, `knocks` and `pushes` stay as they are.
- The copies other modules hold of a parcel follow by themselves; a repair does not write them.
- A command that runs in production has the store and the repo and no log lines. What it needs from those goes into a file in
  the repo.
