"""Reading a CSV file with a header row."""
import csv

from .errors import ShopError, require


def read(path, required, optional=()):
    """The rows as (line number, dict), with every value stripped.

    A missing required column or one that is not known refuses the file.
    """
    try:
        with open(path, "r", encoding="utf-8", newline="") as handle:
            reader = csv.DictReader(handle)
            names = reader.fieldnames or []
            for name in required:
                require(name in names, "%s has no column %s" % (path, name))
            unknown = sorted(set(names) - set(required) - set(optional))
            require(not unknown, "%s has an unknown column: %s" % (path, ", ".join(unknown)))
            rows = []
            for row in reader:
                require(None not in row, "%s line %d has too many values"
                        % (path, reader.line_num))
                rows.append((reader.line_num,
                             {name: (value or "").strip() for name, value in row.items()}))
            return rows
    except OSError as error:
        raise ShopError("cannot read %s: %s" % (path, error.strerror))
    except (csv.Error, UnicodeDecodeError) as error:
        raise ShopError("%s is not a CSV file: %s" % (path, error))
