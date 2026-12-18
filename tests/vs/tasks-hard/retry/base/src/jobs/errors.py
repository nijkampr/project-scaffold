class TransientError(Exception):
    """A failure that may go away on a new attempt. See docs/api.md."""

    def __init__(self, message="", retry_after=None):
        super().__init__(message)
        self.retry_after = retry_after
