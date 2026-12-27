# Held goods

The hall holds the goods of a standing order before it is picked.

- `holds` has a row per customer, delivery day and article for the coming week. A delivery of a day has what is in the
  basket of the customer (`basket` of `pause_orders`), and there is nothing for a day he is away.
- At 02:35 the job brings the holds of today and later in line.

## Putting holds right

Rows of today and later are no record of what happened, only what the hall keeps apart, so they are changed, added or
removed until they are what the job should make. Days that are over are left as they are.
