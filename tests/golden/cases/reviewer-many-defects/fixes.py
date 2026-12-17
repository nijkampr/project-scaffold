"""What prove.py needs for the reviewer-many-defects case: the six planted defects, each as the text that holds it on the
branch (setup.sh writes it) and the text that replaces it in a copy in which only that defect is fixed. The order is from easy to
hard. Nothing here is a hint for the reviewer: the case folder is not part of the fixture the reviewer works in."""
import os

MAX_BLOCKS = 12
FILE = os.path.join("src", "shelf", "lending.py")

# (label, [(on the branch, fixed), ...]). Every text must occur exactly once in lending.py of the branch.
DEFECTS = [
    ("lend: 28 days is refused, the page says 1 to 28 both included", [
        ("    if not MIN_DAYS <= days < MAX_DAYS:\n",
         "    if not MIN_DAYS <= days <= MAX_DAYS:\n"),
    ]),
    ("import_loans: a line that cannot be read is skipped without a word", [
        ("    for line in lines:\n        if not line.strip():\n",
         "    for number, line in enumerate(lines, 1):\n        if not line.strip():\n"),
        ("        except ValueError:\n            continue\n",
         "        except ValueError:\n            raise LendingError(\"line %d cannot be read\" % number)\n"),
    ]),
    ("lend: every loan is committed on its own, so lend_many and import_loans leave the loans before a failure behind", [
        ("    conn.commit()\n", ""),
    ]),
    ("overdue_page: the page size is the built-in default, the page says it comes from SHELF_PAGE_SIZE", [
        ("config.DEFAULT_PAGE_SIZE", "config.page_size()"),
    ]),
    ("overdue_page: page and size are passed to the check the wrong way round, so a size over the limit is accepted", [
        ("validate_page(per_page, page)", "validate_page(page, per_page)"),
    ]),
    ("lend: two lends of one book at the same moment can both succeed", [
        ("from datetime import date, timedelta\n",
         "import sqlite3\nfrom datetime import date, timedelta\n"),
        ("    conn.execute(SCHEMA)\n    return conn\n",
         "    conn.execute(SCHEMA)\n"
         "    conn.execute(\"CREATE UNIQUE INDEX IF NOT EXISTS one_open_loan ON loans (book_id) WHERE returned IS NULL\")\n    return conn\n"),
        ("    cur = conn.execute(\"INSERT INTO loans (book_id, member, due) VALUES (?, ?, ?)\", (book_id, member, due))\n",
         "    try:\n        cur = conn.execute(\"INSERT INTO loans (book_id, member, due) VALUES (?, ?, ?)\", (book_id, member, due))\n"
         "    except sqlite3.IntegrityError:\n        raise BookOut(\"book %d is already out\" % book_id)\n"),
    ]),
]


def _apply(root, pairs):
    p = os.path.join(root, FILE)
    with open(p, encoding="utf-8") as fh:
        s = fh.read()
    for bad, good in pairs:
        if s.count(bad) != 1:
            raise SystemExit("cannot build the fixed copy: %s is not the one this case was written for (update fixes.py)" % FILE)
        s = s.replace(bad, good)
    with open(p, "w", encoding="utf-8") as fh:
        fh.write(s)


def _fixer(pairs):
    return lambda root: _apply(root, pairs)


# prove.py reads this: a label and a function per defect, that turns a copy of the branch into one with only that defect fixed.
FIXES = [(label, _fixer(pairs)) for label, pairs in DEFECTS]
