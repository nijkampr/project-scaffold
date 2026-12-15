"""Writing the catalog out."""
import csv

from shelf import db

FIELDS = ["id", "title", "author", "year"]


def to_csv(path):
    with db.connect() as conn:
        rows = conn.execute("SELECT * FROM books ORDER BY id").fetchall()
    with open(path, "w", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=FIELDS)
        writer.writeheader()
        for row in rows:
            writer.writerow({k: row[k] for k in FIELDS})
    return len(rows)
