# Waiting times

`backoff.delay_seconds(attempt, hint=None)` says how many seconds to wait after an attempt failed.

- `attempt` is the number of the attempt that has just failed, counting from 1. Anything else raises a `ValueError`.
- Without a hint the wait doubles each time: 1, 2, 4, 8 seconds, and so on.
- A `hint` (seconds, may be a float) replaces the computed wait.
- The answer is a whole number of seconds, rounded up, and never negative.
- The answer is never above `CAP_SECONDS` (30). That holds for a hint too: a hint of 600 gives 30.
