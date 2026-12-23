"""What a rental costs. See docs/pricing.md."""
from toolhire.errors import HireError


def rental_price(day_cents, week_cents, days):
    """Whole weeks at the week rate; the days left over at the day rate, never more than one more week."""
    if days < 1:
        raise HireError("a rental is at least one day")
    weeks, rest = divmod(days, 7)
    return weeks * week_cents + min(rest * day_cents, week_cents)
