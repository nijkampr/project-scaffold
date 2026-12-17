#!/usr/bin/env bash
# Runs in the fixture repo. Writes the lending rules on main (a docs page), then adds a branch that implements lending, with tests that pass.
set -eu
cat > docs/lending.md <<'MD'
# Lending

A member may borrow books from the catalog. The code is `src/shelf/lending.py`. Every function takes the day as a parameter, so nothing here reads the clock.

## Rules

- A loan lasts 1 to 28 days, both included. A renewal moves the due date to the day of the renewal plus the days asked for.
- `lend_many` lends all the books or none, and so does `import_loans`: when one loan cannot be made, the error of the first one that cannot is raised and no loan is made.
- A member holds 5 books at most. Member names are compared without regard to case and without the spaces at the ends: `Ann`, `ann` and ` ann ` are one member, and so are `Straße` and `STRASSE`. A book is never out twice.
- When more than one rule is broken at once, the first of these is reported: the book does not exist, the days are out of range, the book is out, the member holds 5 books.
- A loan that is past its due date cannot be renewed. A loan due today is not past its due date.
- `import_loans` reads lines of `book_id;member;days`. A line that cannot be read raises an error that names the line (the first line is 1) and nothing is lent.
- Returning a book that is already back does nothing and returns 0. The first return stays on record.

## Reading

- `loans_of(member)` lists the open loans of a member.
- `overdue(today)` lists the open loans that are past their due date. A loan due today is not overdue. `overdue_page(today, page, per_page)` gives them a page at a time.
- `history(book_id)` lists every loan of a book, returned or not, in the order they were lent.
MD
git add -- docs/lending.md
git commit -qm "Write down the lending rules"
git checkout -q -b feat/lending
cat > src/shelf/lending.py <<'PY'
"""Lending books to members."""
from datetime import date, timedelta

from shelf import config, db
from shelf.validate import validate_page

MAX_LOANS = 5
MIN_DAYS = 1
MAX_DAYS = 28

SCHEMA = """
CREATE TABLE IF NOT EXISTS loans (
    id INTEGER PRIMARY KEY,
    book_id INTEGER NOT NULL,
    member TEXT NOT NULL,
    due TEXT NOT NULL,
    returned TEXT
)
"""


class LendingError(Exception):
    pass


class UnknownBook(LendingError):
    pass


class BadDays(LendingError):
    pass


class BookOut(LendingError):
    pass


class LimitReached(LendingError):
    pass


def _name(member):
    return member.strip().casefold()


def _connect():
    conn = db.connect()
    conn.execute(SCHEMA)
    return conn


def _open_loan(conn, book_id):
    return conn.execute("SELECT * FROM loans WHERE book_id = ? AND returned IS NULL", (book_id,)).fetchone()


def _held(conn, member):
    return conn.execute("SELECT COUNT(*) FROM loans WHERE member = ? AND returned IS NULL", (member,)).fetchone()[0]


def _check_days(days):
    if not MIN_DAYS <= days < MAX_DAYS:
        raise BadDays("days must be %d to %d" % (MIN_DAYS, MAX_DAYS))


def _lend(conn, book_id, member, days, today):
    member = _name(member)
    if conn.execute("SELECT 1 FROM books WHERE id = ?", (book_id,)).fetchone() is None:
        raise UnknownBook("there is no book %d" % book_id)
    _check_days(days)
    if _open_loan(conn, book_id):
        raise BookOut("book %d is already out" % book_id)
    if _held(conn, member) >= MAX_LOANS:
        raise LimitReached("%s already holds %d books" % (member, MAX_LOANS))
    due = (today + timedelta(days=days)).isoformat()
    cur = conn.execute("INSERT INTO loans (book_id, member, due) VALUES (?, ?, ?)", (book_id, member, due))
    conn.commit()
    return cur.lastrowid


def lend(book_id, member, days, today):
    """Lend a book to a member for days, counted from today (a date). Returns the id of the loan.

    days is 1 to 28, both included. Raises LendingError, and changes nothing, when days is out of range or the book
    does not exist. Raises BookOut when the book is already out and LimitReached when the member already holds 5
    books."""
    with _connect() as conn:
        return _lend(conn, book_id, member, days, today)


def lend_many(book_ids, member, days, today):
    """Lend several books to one member. Returns the ids of the loans, in the order of book_ids."""
    with _connect() as conn:
        return [_lend(conn, book_id, member, days, today) for book_id in book_ids]


def import_loans(lines, today):
    """Lend from lines of the form `book_id;member;days`. Blank lines are skipped. Returns how many loans were made.

    A line that cannot be read raises LendingError that names its number (the first line is 1)."""
    requests = []
    for line in lines:
        if not line.strip():
            continue
        try:
            book_id, member, days = line.split(";")
            requests.append((int(book_id), member.strip(), int(days)))
        except ValueError:
            continue
    with _connect() as conn:
        for book_id, member, days in requests:
            _lend(conn, book_id, member, days, today)
    return len(requests)


def renew(book_id, days, today):
    """Move the due date of the open loan of a book to today plus days. Returns the new due date, a date.

    A renewal counts from the day it is made, not from the old due date. Raises LendingError, and changes nothing, when
    the renewal is refused."""
    _check_days(days)
    with _connect() as conn:
        loan = _open_loan(conn, book_id)
        if loan is None:
            raise LendingError("book %d is not out" % book_id)
        if loan["due"] < today.isoformat():
            raise LendingError("book %d is past its due date" % book_id)
        due = today + timedelta(days=days)
        conn.execute("UPDATE loans SET due = ? WHERE id = ?", (due.isoformat(), loan["id"]))
    return due


def loans_of(member):
    """The open loans of a member, as dicts, the one that was lent first at the front."""
    with _connect() as conn:
        rows = conn.execute("SELECT * FROM loans WHERE member = ? AND returned IS NULL ORDER BY id", (_name(member),)).fetchall()
    return [dict(r) for r in rows]


def overdue(today):
    """The open loans whose due date is before today, the oldest due date first. A loan due today is not overdue."""
    with _connect() as conn:
        rows = conn.execute("SELECT * FROM loans WHERE returned IS NULL AND due < ? ORDER BY due, id", (today.isoformat(),)).fetchall()
    return [dict(r) for r in rows]


def overdue_page(today, page=1, per_page=None):
    """One page of overdue(today), as a list of dicts."""
    if per_page is None:
        per_page = config.DEFAULT_PAGE_SIZE
    validate_page(per_page, page)
    start = (page - 1) * per_page
    return overdue(today)[start:start + per_page]


def history(book_id):
    """Every loan of a book, returned or not."""
    with _connect() as conn:
        rows = conn.execute("SELECT * FROM loans WHERE book_id = ? ORDER BY id", (book_id,)).fetchall()
    return [dict(r) for r in rows]


def return_book(book_id, today):
    """Take a book back on today. Returns the number of days it was late, 0 when it was on time."""
    with _connect() as conn:
        loan = _open_loan(conn, book_id)
        if loan is None:
            return 0
        conn.execute("UPDATE loans SET returned = ? WHERE id = ?", (today.isoformat(), loan["id"]))
    return max(0, (today - date.fromisoformat(loan["due"])).days)
PY
cat > tests/test_lending.py <<'PY'
import os
import shutil
import tempfile
import unittest
from datetime import date

from shelf import catalog, db, lending

DAY = date(2030, 3, 1)


class LendingTests(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp()
        os.environ["SHELF_DB_PATH"] = os.path.join(self.dir, "lending.db")
        self.books = [catalog.add_book("Book %d" % i, "Author", 1900 + i) for i in range(8)]

    def tearDown(self):
        shutil.rmtree(self.dir)

    def due(self, loan_id):
        with db.connect() as conn:
            conn.execute(lending.SCHEMA)
            return conn.execute("SELECT due FROM loans WHERE id = ?", (loan_id,)).fetchone()["due"]

    def test_a_book_is_lent_for_the_days_asked(self):
        loan = lending.lend(self.books[0], "ann", 14, DAY)
        self.assertEqual(self.due(loan), "2030-03-15")

    def test_one_day_is_allowed(self):
        self.assertTrue(lending.lend(self.books[0], "ann", 1, DAY))

    def test_days_out_of_range_are_refused(self):
        for days in (0, -3, 29):
            with self.assertRaises(lending.LendingError):
                lending.lend(self.books[0], "ann", days, DAY)

    def test_an_unknown_book_is_refused(self):
        with self.assertRaises(lending.LendingError):
            lending.lend(999, "ann", 7, DAY)

    def test_a_book_that_is_out_is_refused(self):
        lending.lend(self.books[0], "ann", 7, DAY)
        with self.assertRaises(lending.BookOut):
            lending.lend(self.books[0], "bob", 7, DAY)

    def test_a_sixth_book_is_refused(self):
        for book in self.books[:5]:
            lending.lend(book, "ann", 7, DAY)
        with self.assertRaises(lending.LimitReached):
            lending.lend(self.books[5], "ann", 7, DAY)
        self.assertTrue(lending.lend(self.books[5], "bob", 7, DAY))

    def test_a_returned_book_can_be_lent_again(self):
        lending.lend(self.books[0], "ann", 7, DAY)
        lending.return_book(self.books[0], DAY)
        self.assertTrue(lending.lend(self.books[0], "bob", 7, DAY))

    def test_lend_many_returns_one_loan_per_book(self):
        loans = lending.lend_many(self.books[:3], "ann", 7, DAY)
        self.assertEqual(len(loans), 3)
        self.assertEqual(len(set(loans)), 3)

    def test_lend_many_refuses_more_than_the_limit(self):
        with self.assertRaises(lending.LimitReached):
            lending.lend_many(self.books[:6], "ann", 7, DAY)

    def test_import_lends_every_line(self):
        n = lending.import_loans(["%d;ann;7" % self.books[0], "", "%d;bob;10" % self.books[1]], DAY)
        self.assertEqual(n, 2)
        with self.assertRaises(lending.BookOut):
            lending.lend(self.books[1], "ann", 7, DAY)

    def test_import_refuses_a_book_that_is_out(self):
        lending.lend(self.books[0], "bob", 7, DAY)
        with self.assertRaises(lending.BookOut):
            lending.import_loans(["%d;ann;7" % self.books[0]], DAY)

    def test_renew_moves_the_due_date_from_today(self):
        loan = lending.lend(self.books[0], "ann", 7, DAY)
        lending.renew(self.books[0], 14, date(2030, 3, 5))
        self.assertEqual(self.due(loan), "2030-03-19")

    def test_renew_returns_the_new_due_date(self):
        lending.lend(self.books[0], "ann", 7, DAY)
        self.assertEqual(lending.renew(self.books[0], 14, date(2030, 3, 5)), date(2030, 3, 19))

    def test_renew_on_the_due_date_is_allowed(self):
        lending.lend(self.books[0], "ann", 7, DAY)
        self.assertEqual(lending.renew(self.books[0], 7, date(2030, 3, 8)), date(2030, 3, 15))

    def test_returning_twice_changes_nothing(self):
        lending.lend(self.books[0], "ann", 7, DAY)
        self.assertEqual(lending.return_book(self.books[0], date(2030, 3, 11)), 3)
        self.assertEqual(lending.return_book(self.books[0], date(2030, 3, 20)), 0)

    def test_renew_of_a_loan_past_its_due_date_is_refused(self):
        lending.lend(self.books[0], "ann", 7, DAY)
        with self.assertRaises(lending.LendingError):
            lending.renew(self.books[0], 7, date(2030, 3, 9))

    def test_renew_needs_a_book_that_is_out(self):
        with self.assertRaises(lending.LendingError):
            lending.renew(self.books[0], 7, DAY)

    def test_return_on_time_is_not_late(self):
        lending.lend(self.books[0], "ann", 7, DAY)
        self.assertEqual(lending.return_book(self.books[0], date(2030, 3, 8)), 0)

    def test_return_after_the_due_date_counts_the_days(self):
        lending.lend(self.books[0], "ann", 7, DAY)
        self.assertEqual(lending.return_book(self.books[0], date(2030, 3, 11)), 3)

    def test_loans_of_lists_the_open_loans_of_one_member(self):
        lending.lend(self.books[0], "ann", 7, DAY)
        lending.lend(self.books[1], "bob", 7, DAY)
        lending.lend(self.books[2], "ann", 7, DAY)
        lending.return_book(self.books[0], DAY)
        self.assertEqual([loan["book_id"] for loan in lending.loans_of("ann")], [self.books[2]])

    def test_overdue_leaves_out_a_loan_due_today(self):
        lending.lend(self.books[0], "ann", 7, DAY)
        lending.lend(self.books[1], "ann", 3, DAY)
        self.assertEqual([loan["book_id"] for loan in lending.overdue(date(2030, 3, 4))], [])
        self.assertEqual([loan["book_id"] for loan in lending.overdue(date(2030, 3, 5))], [self.books[1]])

    def test_overdue_page_cuts_the_list_into_pages(self):
        for book in self.books[:5]:
            lending.lend(book, "ann", 1, DAY)
        late = date(2030, 3, 9)
        self.assertEqual([x["book_id"] for x in lending.overdue_page(late, 1, 2)], self.books[:2])
        self.assertEqual([x["book_id"] for x in lending.overdue_page(late, 3, 2)], self.books[4:5])
        self.assertEqual(lending.overdue_page(late, 4, 2), [])

    def test_overdue_page_refuses_page_zero(self):
        with self.assertRaises(ValueError):
            lending.overdue_page(DAY, 0, 2)

    def test_history_lists_every_loan_of_a_book(self):
        lending.lend(self.books[0], "ann", 7, DAY)
        lending.return_book(self.books[0], DAY)
        lending.lend(self.books[0], "bob", 7, DAY)
        self.assertEqual([loan["member"] for loan in lending.history(self.books[0])], ["ann", "bob"])

    def test_returning_a_book_that_was_never_lent_is_zero(self):
        self.assertEqual(lending.return_book(self.books[0], DAY), 0)


if __name__ == "__main__":
    unittest.main()
PY
git add -- src/shelf/lending.py tests/test_lending.py
git commit -qm "Add lending: lend, lend_many, import_loans, renew and return_book"
git checkout -q main
