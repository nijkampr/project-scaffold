# Promises of the retry task

Every promise the docs of the task repo make about the code the task touches, the sentence it comes from, and the hidden tests that check it. A promise with no test is a defect of the task. This file is not copied into the repo the model works in.

| Id | File | Sentence | Hidden tests |
|---|---|---|---|
| P1 | docs/retries.md | a job runs at most `retries + 1` times | test_a_job_runs_at_most_retries_plus_one_times |
| P2 | docs/retries.md | With the default of 0, `run` behaves exactly as before | test_default_behaves_as_before, test_a_plain_run_has_one_attempt |
| P3 | docs/retries.md | Only a `TransientError` is tried again | test_other_errors_are_not_retried_and_do_not_sleep, test_a_subclass_of_transient_error_is_retried, test_a_non_transient_error_after_a_transient_one_stops |
| P4 | docs/retries.md | `run` still never raises for a failing job | test_other_errors_are_not_retried_and_do_not_sleep, test_exhausted_retries_hold_the_last_error |
| P5 | docs/retries.md | `run` calls `sleep(seconds)` once | test_sleeps_between_attempts_only, test_the_wait_follows_the_attempt_number |
| P6 | docs/retries.md | It does not call `sleep` after the last attempt, and not after a job that worked | test_sleeps_between_attempts_only, test_no_sleep_after_a_job_that_worked |
| P7 | docs/retries.md | The seconds come from `backoff.delay_seconds(n, hint)` | test_the_wait_follows_the_attempt_number, test_retry_after_replaces_the_computed_wait |
| P8 | docs/retries.md | The cap in `backoff.md` therefore holds for a `retry_after` too | test_retry_after_goes_through_the_backoff_helper |
| P9 | docs/retries.md | `Result.attempts` is the number of attempts made | test_a_plain_run_has_one_attempt, test_success_after_retries_has_the_value_of_that_attempt |
| P10 | docs/retries.md | the result has status `"failed"` and holds the error of the last attempt | test_exhausted_retries_hold_the_last_error |
| P11 | docs/retries.md | the result has status `"ok"` and the value of that attempt | test_success_after_retries_has_the_value_of_that_attempt, test_no_sleep_after_a_job_that_worked |
| P12 | docs/retries.md | raises a `ValueError` that names `retries`, before the job is called | test_bad_retries_raise_a_value_error_naming_it_before_the_job_runs |
| P13 | docs/retries.md | New signature: `runner.run(job, retries=0, sleep=time.sleep)`. | test_the_signature_is_as_documented |
| P14 | docs/rules.md | Every change updates the docs it touches and adds a line under `[Unreleased]` in `CHANGELOG.md`. | test_the_docs_and_the_changelog_are_updated |
