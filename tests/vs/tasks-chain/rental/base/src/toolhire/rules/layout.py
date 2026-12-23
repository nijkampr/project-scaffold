"""Plain text tables and pages, the same for every list and every paper the shop prints."""


def table(headers, rows, right=()):
    """Columns as wide as their widest cell. The columns numbered in `right` are set to the right, for amounts and counts."""
    cells = [[str(value) for value in row] for row in [headers] + list(rows)]
    widths = [max(len(row[i]) for row in cells) for i in range(len(headers))]
    lines = []
    for row in cells:
        parts = [value.rjust(widths[i]) if i in right else value.ljust(widths[i]) for i, value in enumerate(row)]
        lines.append("  ".join(parts).rstrip())
    return "\n".join(lines)


def heading(title, width=60):
    return "%s\n%s" % (title, "=" * min(width, max(len(title), 1)))


def wrap(text, width=72):
    """Words of a note set into lines no longer than `width`; a word longer than that stands on its own."""
    lines, line = [], ""
    for word in text.split():
        if line and len(line) + 1 + len(word) > width:
            lines.append(line)
            line = word
        else:
            line = word if not line else line + " " + word
    if line:
        lines.append(line)
    return lines


def write_page(path, lines):
    with open(path, "w", encoding="utf-8") as handle:
        handle.write("\n".join(lines).rstrip() + "\n")
