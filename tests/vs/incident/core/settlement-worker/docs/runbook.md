# Runbook: a customer paid and the order is not paid

#+ 2025-08-01 docs: a runbook for orders that stay open
1. Find the order in the checkout log by shop and amount. It gives the order, payment and job id.
2. Look at the settlement worker log for the job. `settlement opened` means the payment arrived here.
3. Look at the ledger log for the job. `booked` means the money is in the books.
4. A job that is booked and has no `settlement complete` is stuck on the side of the worker.
5. A job without a `webhook accepted` line never heard from the provider: look at the gateway log.
#-

#+ 2025-11-27 docs: runbook, lock errors and bank transfers
- Lock errors during the night run are retried. They rarely matter.
- A bank transfer stays pending until the funds arrive, which the provider announces with a webhook.
#-

#+ 2026-02-02 docs: runbook, deferred settlements
- Bank transfers are settled by the `settle-deferred` run, every morning at 05:00.
#-
