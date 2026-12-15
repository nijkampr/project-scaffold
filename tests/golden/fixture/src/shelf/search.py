"""Finding books."""
from shelf import db


def find(text):
    like = "%" + text.lower() + "%"
    with db.connect() as conn:
        rows = conn.execute(
            "SELECT * FROM books WHERE lower(title) LIKE ? OR lower(author) LIKE ? ORDER BY title",
            (like, like),
        ).fetchall()
    return [dict(r) for r in rows]


def by_year(year):
    with db.connect() as conn:
        rows = conn.execute("SELECT * FROM books WHERE year = ? ORDER BY title", (year,)).fetchall()
    return [dict(r) for r in rows]
