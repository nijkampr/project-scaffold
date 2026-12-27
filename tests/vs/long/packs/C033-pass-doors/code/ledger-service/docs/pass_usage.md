# Free deliveries a day

The planning of the vans wants to know how many free deliveries a day has.

- `moves` has the free orders as the checkout tells them: `order` with the day it is for, and `called_off`.
- At 23:50 the run counts the orders for delivery that day, without those called off. The day of the order is not
  asked: the vans drive on the day of delivery, so an order placed last week counts today. That is no mistake.
