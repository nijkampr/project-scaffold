import unittest

from jobs import runner


class RunnerTest(unittest.TestCase):
    def test_ok(self):
        r = runner.run(lambda: 42)
        self.assertEqual((r.status, r.value, r.error), ("ok", 42, None))

    def test_a_failing_job_is_a_result_not_a_raise(self):
        def job():
            raise KeyError("x")
        r = runner.run(job)
        self.assertEqual(r.status, "failed")
        self.assertIsInstance(r.error, KeyError)
        self.assertIsNone(r.value)


if __name__ == "__main__":
    unittest.main()
