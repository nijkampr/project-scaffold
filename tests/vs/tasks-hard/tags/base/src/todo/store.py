"""The todo file. See docs/format.md."""
import json
import os


class StoreError(ValueError):
    pass


def load(path):
    if not os.path.exists(path):
        return []
    try:
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
    except ValueError:
        raise StoreError("%s is not a todo file" % path)
    if not isinstance(data, dict) or data.get("version") != 1:
        raise StoreError("unsupported version %s" % (data.get("version") if isinstance(data, dict) else None))
    return [dict(i) for i in data["items"]]


def save(path, items):
    with open(path, "w", encoding="utf-8") as f:
        json.dump({"version": 1, "items": items}, f, indent=2)
        f.write("\n")
