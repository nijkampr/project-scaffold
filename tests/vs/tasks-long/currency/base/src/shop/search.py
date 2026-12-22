"""Looking a word up in the names of products, customers and suppliers."""
from .errors import require

_QUERIES = (
    ("product", "SELECT sku AS key, name FROM products ORDER BY sku"),
    ("customer", "SELECT id AS key, name FROM customers ORDER BY id"),
    ("supplier", "SELECT id AS key, name FROM suppliers ORDER BY id"),
)


def rows(conn, text):
    """(kind, key, name) of every record whose key or name holds the text."""
    word = (text or "").strip().lower()
    require(word != "", "give a word to look for")
    result = []
    for kind, sql in _QUERIES:
        for row in conn.execute(sql):
            if word in row["name"].lower() or word == str(row["key"]).lower():
                result.append((kind, row["key"], row["name"]))
    return result


def render(items):
    if not items:
        return "Nothing found."
    return "\n".join("%s %s  %s" % item for item in items)
