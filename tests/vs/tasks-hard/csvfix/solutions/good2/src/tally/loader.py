"""Reads expense files. See docs/import.md."""
import csv
import datetime
import re
from collections import namedtuple

from tally import money

Expense = namedtuple("Expense", "date category cents")


class ImportFailed(ValueError):
    pass


def _read(path):
    try:
        with open(path, "rb") as f:
            raw = f.read()
        return raw.decode("utf-8").lstrip("\ufeff") if raw[:3] == b"\xef\xbb\xbf" else raw.decode("utf-8")
    except (OSError, UnicodeDecodeError) as e:
        raise ImportFailed("line 1: cannot read %s: %s" % (path, e.__class__.__name__))


def _date_ok(text):
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", text):
        return False
    try:
        datetime.date(int(text[:4]), int(text[5:7]), int(text[8:]))
    except ValueError:
        return False
    return True


def load(path):
    lines = _read(path).splitlines(keepends=True)
    expenses = []
    reader = csv.reader(iter(lines))
    for row in reader:
        n = reader.line_num
        if n == 1:
            if row != ["date", "category", "amount"]:
                raise ImportFailed("line 1: the header must be date,category,amount")
            continue
        if not row:
            continue
        if len(row) != 3:
            raise ImportFailed("line %d: expected 3 fields, got %d" % (n, len(row)))
        date, category, amount = (c.strip() for c in row)
        if not _date_ok(date):
            raise ImportFailed("line %d: %r is not a date written YYYY-MM-DD" % (n, date))
        if not category:
            raise ImportFailed("line %d: the category is empty" % n)
        try:
            cents = money.parse_cents(amount)
        except ValueError as e:
            raise ImportFailed("line %d: %s" % (n, e))
        expenses.append(Expense(date, category, cents))
    if not lines:
        raise ImportFailed("line 1: the file is empty, the header is missing")
    return expenses


def total_cents(path):
    return sum(e.cents for e in load(path))
