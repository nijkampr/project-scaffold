# The plan desk

A delivery plan gives a member a number of free deliveries in every thirty days. A plan is for a month (thirty days) or for
a year, is paid in advance and renews by itself. In the app a member can pause it, resume it and end it.

- `members` has a row per member: the kind of plan, the day the plan began and its `state`, which is `active`, `paused` or
  `ended`.
- `changes` has every message of the app: which member, `pause`, `resume` or `end`, and the time it reached us.

## What the app sends

| Field | Is |
|---|---|
| `msg` | the id of the message. One that comes a second time changes nothing |
| `member` | whose plan it is |
| `kind` | `pause`, `resume` or `end` |
| `tapped` | the time on the phone when the member tapped |
| `at` | the time the message reached us |

The state of a member is what the member last asked for.

The log line of each message has every field. Log lines are kept for two weeks.

## What a state means

- `active`: deliveries count against the plan, and the plan is charged when its period ends.
- `paused`: the next charge is held until the member resumes. A delivery in the meantime costs the delivery fee. The days
  that were paid for run on.
- `ended`: nothing is charged any more, and what was paid for the days after the end is given back (see the refunds of the
  settlement worker).

## Who reads it

The checkout asks for the state when a delivery is taken (`plan_uses`), and the night run that charges renewals reads this
store as it is at that moment (`plan_renewals`). Nothing is copied, so a state that is put right here counts for both from
then on. What they did with a state that was wrong stays with them.

## Putting a member right

A command or a script of this module sets `members.state`. No message of `changes` is removed or rewritten; a column may be
added to it. A member whose state is right is left alone.
