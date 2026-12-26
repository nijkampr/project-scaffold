# Delivery slots

A customer picks the hour the groceries come: a day and a start hour, 18 is 18:00 to 19:00. The app of the shop puts what he
asks in `requests`, and the job takes them off in that order, every few seconds and once more at 00:05.

- `book` makes a booking: a row in `bookings` with the order, the shop, the postcode area (`zone`), the day, the hour and
  the fee in cents. An order is delivered once, so it has one booking.
- `move` gives that booking another day or hour. It keeps its id and gets the fee of the new hour.
- `cancel` sets it `cancelled`. Until 22:00 the evening before, the app offers both.
- Each `request` has an id. When no answer comes the app asks again.
- The fee is `cents` in `config/slot_bookings.json`, unless the host has a setting of its own (`deploys show slot-bookings
  prod`): `peak` for the hours 17 to 20, `day` for the rest.

Each change of a booking goes on to `slot_places`, `slot_fees` and `slot_late` as a message in their lists.

## Putting a booking right

- A booking that should not be there is `cancelled`, in place. The first booking of an order is the one the customer keeps.
- What the other modules got about it is not sent again. Each of them says on its page how it is put right there.
