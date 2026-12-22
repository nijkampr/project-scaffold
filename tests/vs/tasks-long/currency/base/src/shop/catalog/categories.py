"""Product categories. A category only groups products in lists."""
from ..db.connect import insert
from ..errors import require


def _clean(name):
    text = (name or "").strip()
    require(text != "", "a category needs a name")
    require(len(text) <= 60, "category name longer than 60 characters")
    return text


def find(conn, name):
    """The category with this name, or None."""
    return conn.execute(
        "SELECT id, name FROM categories WHERE name = ?", (_clean(name),)).fetchone()


def ensure(conn, name):
    """The id of the category, which is made when it does not exist yet."""
    row = find(conn, name)
    if row is not None:
        return row["id"]
    return insert(conn, "categories", {"name": _clean(name)})


def all_categories(conn):
    """Every category with the number of products in it, by name."""
    rows = conn.execute(
        """SELECT c.id, c.name, COUNT(p.id) AS products
           FROM categories c LEFT JOIN products p ON p.category_id = c.id
           GROUP BY c.id, c.name ORDER BY c.name""").fetchall()
    return [dict(row) for row in rows]


def rename(conn, old, new):
    """Give a category another name."""
    row = find(conn, old)
    require(row is not None, "no category %s" % old)
    require(find(conn, new) is None, "there is already a category %s" % new)
    conn.execute("UPDATE categories SET name = ? WHERE id = ?", (_clean(new), row["id"]))
