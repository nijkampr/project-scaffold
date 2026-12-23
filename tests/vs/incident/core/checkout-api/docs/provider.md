# Payment provider

A request is given `provider.timeout_seconds` to answer. A request that times out is tried again with the same
idempotency key. After the last attempt the order is marked failed and the shopper can try again.
