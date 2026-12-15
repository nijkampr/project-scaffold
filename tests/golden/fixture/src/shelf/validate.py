"""Checks on input, before it reaches the database."""

MAX_PER_PAGE = 100
MIN_YEAR = 1450


class ValidationError(ValueError):
    pass


def validate_year(year):
    if not isinstance(year, int) or year < MIN_YEAR:
        raise ValidationError("year must be a whole number from %d" % MIN_YEAR)
    return year


def validate_title(title):
    title = title.strip()
    if not title:
        raise ValidationError("title is empty")
    return title


def validate_page(page, per_page):
    if page < 1:
        raise ValidationError("pages start at 1")
    if per_page < 1 or per_page > MAX_PER_PAGE:
        raise ValidationError("per_page must be 1 to %d" % MAX_PER_PAGE)
