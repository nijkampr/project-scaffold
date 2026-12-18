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
    if not isinstance(data, dict) or data.get("version") not in (1, 2):
        raise StoreError("unsupported version %s" % (data.get("version") if isinstance(data, dict) else None))
    return [dict(i) for i in data["items"]]


def save(path, items):
    tagged = any(i.get("tags") for i in items)
    if tagged:
        data = {"version": 2, "items": [dict(i, tags=list(i.get("tags", []))) for i in items]}
    else:
        data = {"version": 1, "items": [{k: v for k, v in i.items() if k != "tags"} for i in items]}
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)
        f.write("\n")
