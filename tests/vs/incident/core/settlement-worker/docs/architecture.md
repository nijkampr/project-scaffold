# Architecture

#+ 2025-05-30 docs: how the services fit together
checkout-api takes orders and talks to the provider. The provider's webhooks come in through the gateway.
The worker opens a settlement job for each authorised payment, asks the ledger to book it and marks it settled when
the booking event arrives.
#-

#+ 2025-08-14 docs: architecture, the gateway limits
The gateway accepts request bodies up to 256 KB. A webhook lists every article of a basket, so large baskets make
large webhooks.
#-

#+ 2025-10-16 docs: architecture, configuration
Settings come from `config/base.json`, then `config/env/<environment>.json`, then what is set on the host. What runs
in an environment is the tagged version the deploy records name, which is not always what is on main.
#-
