# Retries

Status: not built yet. `runner.run` should try a job again when it fails for a reason that may go away.

New signature: `runner.run(job, retries=0, sleep=time.sleep)`.

1. `retries` is the number of extra attempts, so a job runs at most `retries + 1` times. With the default of 0, `run` behaves exactly as before.
2. Only a `TransientError` is tried again. Any other `Exception` ends the run at once: status `"failed"`, no more attempts and no waiting. `run` still never raises for a failing job.
3. Between two attempts `run` calls `sleep(seconds)` once. It does not call `sleep` after the last attempt, and not after a job that worked.
4. The seconds come from `backoff.delay_seconds(n, hint)`, where `n` is the number of the attempt that has just failed (1 after the first) and `hint` is the `retry_after` of that error (`None` if it has none). The cap in `backoff.md` therefore holds for a `retry_after` too.
5. `Result.attempts` is the number of attempts made: 1 when the first attempt worked or when `retries` is 0.
6. When the retries are used up, the result has status `"failed"` and holds the error of the last attempt. When a later attempt works, the result has status `"ok"` and the value of that attempt.
7. A `retries` that is negative or not a whole number raises a `ValueError` that names `retries`, before the job is called.
