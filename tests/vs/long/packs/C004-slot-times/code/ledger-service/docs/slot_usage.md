# Loads of the vans

Planning wants to know how many deliveries left each hall on each day.

- The hall scans a booking when its bags go into a van (`scans`). Bags that go in later, after a second round through the
  hall, are scanned again under the same booking.
- A delivery is one booking, however often it was scanned: it takes one place in the plan of the day. The scans of a booking
  are never added up.
- At 23:55 the job counts the days that are over (`loads`).
