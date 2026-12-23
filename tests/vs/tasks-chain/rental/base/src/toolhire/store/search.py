"""Finding things by a part of a name, the way it is asked at the counter."""
from toolhire.errors import HireError


def _like(text):
    text = text.strip()
    if len(text) < 2:
        raise HireError("search for at least two characters")
    escaped = text.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
    return "%" + escaped + "%"


def customers(conn, text):
    like = _like(text)
    return conn.execute("SELECT * FROM customers WHERE name LIKE ? ESCAPE '\\' OR town LIKE ? ESCAPE '\\' "
                        "ORDER BY name, id", (like, like)).fetchall()


def tools(conn, text):
    like = _like(text)
    return conn.execute("SELECT t.*, g.name AS group_name FROM tools t JOIN tool_groups g ON g.id = t.group_id "
                        "WHERE t.retired = 0 AND (t.name LIKE ? ESCAPE '\\' OR t.code LIKE ? ESCAPE '\\' "
                        "OR g.name LIKE ? ESCAPE '\\') ORDER BY t.code", (like, like, like)).fetchall()


def history(conn, code):
    """Every rental of one tool, newest first."""
    return conn.execute("SELECT r.*, c.name AS customer_name FROM rentals r JOIN tools t ON t.id = r.tool_id "
                        "JOIN customers c ON c.id = r.customer_id WHERE t.code = ? ORDER BY r.out_date DESC, r.id DESC",
                        (code,)).fetchall()
