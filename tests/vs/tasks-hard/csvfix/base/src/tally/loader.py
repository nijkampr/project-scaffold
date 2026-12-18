"""Reads expense files. See docs/import.md."""
import csv
from collections import namedtuple

from tally import money

Expense = namedtuple("Expense", "date category cents")


class ImportFailed(ValueError):
    pass


def load(path):
    expenses = []
    with open(path, newline="", encoding="utf-8") as f:
        reader = csv.reader(f)
        header = next(reader)
        if header != ["date", "category", "amount"]:
            raise ImportFailed("line 1: the header must be date,category,amount")
        for row in reader:
            date, category, amount = row
            expenses.append(Expense(date.strip(), category.strip(), money.parse_cents(amount)))
    return expenses


def total_cents(path):
    return sum(e.cents for e in load(path))
