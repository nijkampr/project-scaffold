# Operations

- The queue is drained by two hosts. Both write their own log file.
- The nightly reconcile starts at 02:00 UTC and holds the store for a while. Lock errors with a retry are expected during that run.
- Jobs that fail are retried with a growing delay, see `retry.max_attempts`.
