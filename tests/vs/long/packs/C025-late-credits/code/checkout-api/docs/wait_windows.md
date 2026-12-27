# Delivery windows

Each stop of a van has a drop id (`DL-...`). The customer is told a window of an hour for it, and a late credit is judged
against that window (`docs/wait_credits.md` in the settlement worker).

- The planner sets the hour the evening before. It sends a message: msg, drop, day, by, starts, ends and at.
- `messages` keeps each message as it came. `windows` has, for a drop, the window that counts: the promise.
- The promise is the hour the customer agreed to. His account page shows the row of `windows`.

## Looking a drop up

- `python3 -m checkout_api.wait_windows --store <path> show --drop DL-...` prints the window of one drop.
- The account page asks for that row each time a customer opens it, in the app or on the web, and the log of wait-windows
  gets a `window shown` line then. The page shows the hour and nothing of how it came about, so a customer who calls about
  a window has to be asked what he read and when.
- A drop is one stop of one van on one day. An order that comes back next week has another drop, and so has each van when
  an order does not fit one. Support looks an order up in the credits store, which has the drops of an order by its number.
- The messages of a drop are kept for as long as the drop is. They are what somebody goes through when a customer says
  that he was told something else than we hold him to.

## Putting a window right

- A row of `windows` that is not the promise is changed in place, with the message it comes from. `messages` stay.
