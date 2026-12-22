"""Why goods come back. A reason is optional."""
from ..errors import require

REASONS = ("damaged", "wrong-item", "unwanted", "other")


def check(reason):
    """Return the reason, or None, and refuse one that is not known."""
    require(reason is None or reason in REASONS,
            "a reason is one of %s" % ", ".join(REASONS))
    return reason
