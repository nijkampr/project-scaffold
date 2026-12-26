# Places of the halls

A hall can pack and drive so many deliveries in an hour. The app offers an hour while the hall of the customer has a place.

- `zones` says which hall drives a postcode area. A row is changed on the morning an area goes to another hall, and from
  then on that hall has all its deliveries, also the ones that were booked before.
- `messages` is what the bookings send: `take` for an hour, `release` when it is free again. A move is one of each.
- `taken` has the places in use per hall, day and hour: the bookings that hold a place in that hour, in the areas of that
  hall. The job takes the new messages every few minutes and at 00:10.

## Putting a count right

- `taken` is no record of what happened, only a sum, so a row of today or later is set to what it should be. The count of a
  day that is over is used by nothing.
- A booking that was cancelled by hand holds no place. Its message says so: a `release` in `messages`, or a count without it.
