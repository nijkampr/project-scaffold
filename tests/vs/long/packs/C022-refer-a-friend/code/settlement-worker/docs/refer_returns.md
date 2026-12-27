# Credit that goes back

When the friend's order is given back, the credit that it gave goes back too. `feed.take` keeps what the refund desk sends,
and at 02:20 the run sets the grants of such an order to `withdrawn` (`refer_rewards`) and notes it in `taken`.

- The rule is about an order that is given back in full. A customer who keeps the groceries keeps the credit.
- A grant that was `used` stays as it is.
- The old desk sends one refund for a whole order, of kind `order`.

## Putting it right

A grant that was taken back and should not have been is put right in `refer_rewards`, see its page. The rows of `taken`
stay: they say what happened.
