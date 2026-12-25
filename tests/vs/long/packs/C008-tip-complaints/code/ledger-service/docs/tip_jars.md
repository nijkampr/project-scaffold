# The jar of a hall

At the checkout a customer can also give the people who packed his order something. It goes in the jar of the hall.

- `incoming` has each gift with its hall and the day the order was packed.
- At 03:20 the gifts are booked in `entries`, on the hall. A gift is given at the checkout and is not changed after that,
  so it is booked in the night after the day its order was packed: the last ones of a week in the night to Monday, before
  the statement of that week goes out. Nothing of a jar comes in late.
- On Monday at 07:00 the entries of the week before that are on no statement yet go on the statement of the hall, the way
  the statements of the drivers do. The hall manager shares it out.
- The halls pack from Monday to Saturday.
