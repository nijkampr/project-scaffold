"""Loading books from the old card index, one `title;author;year` line per card."""


def parse_line(line):
    title, author, year = [part.strip() for part in line.split(";")]
    year = int(year)
    if year < 1150:
        raise ValueError("year %d is too early for the card index" % year)
    return {"title": title, "author": author, "year": year}


def load(conn, lines):
    """Insert every card into the open connection and return how many were added."""
    count = 0
    for line in lines:
        if not line.strip():
            continue
        book = parse_line(line)
        conn.execute(
            "INSERT INTO books (title, author, year) VALUES (?, ?, ?)",
            (book["title"], book["author"], book["year"]),
        )
        count += 1
    return count
