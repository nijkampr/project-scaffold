"""Runs one job. See docs/api.md."""


class Result:
    def __init__(self, status, value=None, error=None):
        self.status = status
        self.value = value
        self.error = error

    def __repr__(self):
        return "Result(%r, value=%r, error=%r)" % (self.status, self.value, self.error)


def run(job):
    try:
        return Result("ok", value=job())
    except Exception as e:
        return Result("failed", error=e)
