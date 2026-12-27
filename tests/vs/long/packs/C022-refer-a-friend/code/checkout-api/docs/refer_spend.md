# Credit at checkout

A customer with credit from an invitation can have it taken off an order. `apply.apply` keeps what was taken off:
`spends`, one row for an order. A grant is used whole and once, and `refer_rewards` is told, which marks it `used` there.

This store has only what came off an order. What a customer has, or had, is in the grants of `refer_rewards`.
