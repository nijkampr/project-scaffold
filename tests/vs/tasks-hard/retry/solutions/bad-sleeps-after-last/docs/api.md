# Public functions

**`runner.run(job, retries=0, sleep=time.sleep)`**: calls `job()` with no arguments and returns a `Result`. When the job returns, the result has status `"ok"` and the value in `value`. When it raises an `Exception`, the result has status `"failed"` and the exception in `error`. `run` itself never raises for a failing job. With `retries`, a `TransientError` is tried again, see `retries.md`.

**`runner.Result`**: has `status`, `value`, `error` and `attempts`. A field that does not apply is `None`.

**`errors.TransientError(message="", retry_after=None)`**: an error that says a new attempt may work. `retry_after` is a number of seconds the other side asked us to wait, or `None`.

**`backoff.delay_seconds(attempt, hint=None)`**: see `backoff.md`.
