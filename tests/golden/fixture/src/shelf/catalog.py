"""Adding and reading books."""
from shelf import db
from shelf.validate import validate_title, validate_year


def add_book(title, author, year):
    title = validate_title(title)
    year = validate_year(year)
    with db.connect() as conn:
        cur = conn.execute(
            "INSERT INTO books (title, author, year) VALUES (?, ?, ?)",
            (title, author, year),
        )
        return cur.lastrowid


def get_book(book_id):
    with db.connect() as conn:
        row = conn.execute("SELECT * FROM books WHERE id = ?", (book_id,)).fetchone()
    return dict(row) if row else None


def all_books():
    with db.connect() as conn:
        rows = conn.execute("SELECT * FROM books ORDER BY id").fetchall()
    return [dict(r) for r in rows]
