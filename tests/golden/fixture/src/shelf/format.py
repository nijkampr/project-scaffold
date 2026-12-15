"""Text for the terminal."""


def one_line(book):
    return "%s: %s, %s (%d)" % (book["id"], book["title"], book["author"], book["year"])


def table(books):
    return "\n".join(one_line(b) for b in books)
