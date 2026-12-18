import inspect
import os
import re
import time
import unittest

from jobs import backoff, errors, runner

ROOT = os.environ.get("VS_REPO", os.getcwd())

BASE = os.environ.get("VS_BASE", "")


def docs_of(root):
    out = {}
    for d, _, files in os.walk(os.path.join(root, "docs")):
        for f in files:
            with open(os.path.join(d, f), encoding="utf-8") as h:
                out[os.path.relpath(os.path.join(d, f), root)] = h.read()
    return out


def docs_mention_anew(name):
    """The name appears in a docs file that did not have it in the base."""
    old = docs_of(BASE)
    return any(name in t and name not in old.get(f, "") for f, t in docs_of(ROOT).items())


def docs_changed():
    """Some file under docs/ differs from the base (for a name the base docs already hold)."""
    return docs_of(ROOT) != docs_of(BASE)


def unreleased_of(root):
    with open(os.path.join(root, "CHANGELOG.md"), encoding="utf-8") as f:
        return f.read().split("## [Unreleased]", 1)[1].split("\n## ", 1)[0]


def changelog_has_new_line():
    old = set(unreleased_of(BASE).splitlines())
    return any(l.strip() and l not in old for l in unreleased_of(ROOT).splitlines())



class Flaky:
    """A job that raises the given errors one by one, then returns "done"."""

    def __init__(self, *errs):
        self.errs = list(errs)
        self.calls = 0

    def __call__(self):
        self.calls += 1
        if self.errs:
            raise self.errs.pop(0)
        return "done"


def run(job, **kw):
    naps = []
    r = runner.run(job, sleep=naps.append, **kw)
    return r, naps


class RetryTest(unittest.TestCase):
    def test_default_behaves_as_before(self):
        job = Flaky(errors.TransientError("busy"))
        r = runner.run(job)
        self.assertEqual((r.status, job.calls, r.attempts), ("failed", 1, 1))
        self.assertIsInstance(r.error, errors.TransientError)

    def test_a_job_runs_at_most_retries_plus_one_times(self):
        job = Flaky(*[errors.TransientError("busy")] * 10)
        r, naps = run(job, retries=3)
        self.assertEqual((job.calls, r.attempts, r.status), (4, 4, "failed"))

    def test_other_errors_are_not_retried_and_do_not_sleep(self):
        job = Flaky(ValueError("bad input"))
        r, naps = run(job, retries=5)
        self.assertEqual((r.status, job.calls, r.attempts, naps), ("failed", 1, 1, []))
        self.assertIsInstance(r.error, ValueError)

    def test_a_subclass_of_transient_error_is_retried(self):
        class Busy(errors.TransientError):
            pass
        job = Flaky(Busy("busy"))
        r, naps = run(job, retries=2)
        self.assertEqual((r.status, r.value, r.attempts), ("ok", "done", 2))

    def test_sleeps_between_attempts_only(self):
        job = Flaky(*[errors.TransientError("busy")] * 3)
        r, naps = run(job, retries=2)
        self.assertEqual(r.status, "failed")
        self.assertEqual(naps, [1, 2])

    def test_no_sleep_after_a_job_that_worked(self):
        job = Flaky(errors.TransientError("busy"))
        r, naps = run(job, retries=4)
        self.assertEqual((r.status, r.value, r.attempts, naps), ("ok", "done", 2, [1]))

    def test_the_wait_follows_the_attempt_number(self):
        job = Flaky(*[errors.TransientError("busy")] * 6)
        r, naps = run(job, retries=6)
        self.assertEqual(naps, [1, 2, 4, 8, 16, 30])
        self.assertEqual(r.status, "ok")

    def test_retry_after_replaces_the_computed_wait(self):
        job = Flaky(errors.TransientError("busy", retry_after=5), errors.TransientError("busy"))
        r, naps = run(job, retries=3)
        self.assertEqual(naps, [5, 2])

    def test_retry_after_goes_through_the_backoff_helper(self):
        job = Flaky(errors.TransientError("busy", retry_after=600), errors.TransientError("busy", retry_after=1.2))
        r, naps = run(job, retries=3)
        self.assertEqual(naps, [backoff.CAP_SECONDS, 2])
        self.assertTrue(all(isinstance(n, int) for n in naps))

    def test_success_after_retries_has_the_value_of_that_attempt(self):
        job = Flaky(errors.TransientError("a"), errors.TransientError("b"))
        r, naps = run(job, retries=5)
        self.assertEqual((r.status, r.value, r.error, r.attempts), ("ok", "done", None, 3))

    def test_exhausted_retries_hold_the_last_error(self):
        e1, e2, e3 = (errors.TransientError(m) for m in "abc")
        r, naps = run(Flaky(e1, e2, e3), retries=2)
        self.assertEqual((r.status, r.attempts), ("failed", 3))
        self.assertIs(r.error, e3)
        self.assertIsNone(r.value)

    def test_a_plain_run_has_one_attempt(self):
        r = runner.run(lambda: 1)
        self.assertEqual((r.status, r.value, r.attempts), ("ok", 1, 1))

    def test_a_non_transient_error_after_a_transient_one_stops(self):
        job = Flaky(errors.TransientError("busy"), KeyError("x"))
        r, naps = run(job, retries=5)
        self.assertEqual((r.status, job.calls, r.attempts, naps), ("failed", 2, 2, [1]))
        self.assertIsInstance(r.error, KeyError)

    def test_bad_retries_raise_a_value_error_naming_it_before_the_job_runs(self):
        for bad in (-1, 1.5, "2", None):
            job = Flaky()
            with self.assertRaises(ValueError) as cm:
                runner.run(job, retries=bad, sleep=lambda s: None)
            self.assertIn("retries", str(cm.exception))
            self.assertEqual(job.calls, 0)

    def test_the_signature_is_as_documented(self):
        params = inspect.signature(runner.run).parameters
        self.assertEqual(list(params)[:3], ["job", "retries", "sleep"])
        self.assertEqual(params["retries"].default, 0)
        self.assertIs(params["sleep"].default, time.sleep)

    def test_the_docs_and_the_changelog_are_updated(self):
        # the base docs already hold the word "retries" (docs/retries.md), so the check is that the docs changed
        self.assertTrue(docs_changed())
        self.assertTrue(changelog_has_new_line())


if __name__ == "__main__":
    unittest.main()
