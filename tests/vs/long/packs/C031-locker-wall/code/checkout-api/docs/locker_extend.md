# Longer codes

Support can give the code of a waiting parcel some more hours, when a customer calls in time. It tells the wall the way the
locker codes do (`docs/locker_codes.md`), with rows in a `pushes` of its own.

- `extensions` has what was given and who gave it. `until` of the parcel and of the extension is in UTC.
- What a customer was told holds. A wall only knows what it was sent.
