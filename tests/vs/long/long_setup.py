#!/usr/bin/env python3
"""Changes to a built setup of the long session. Used by run-long.sh.

    long_setup.py sections COMMON LIST CLAUDE.md     appends the kit sections of one repo
    long_setup.py no-review HOME REPO...             takes the reviewer out of a kit setup
    long_setup.py named PATH... -- FOLDER...         the first text file under a folder that names one of the paths

no-review removes the two reviewer agents, every sentence about review in the definition of done of each repo and the
pointer to the reviewer in the description of the analyst. Nothing else changes. When one of these is not there to be
removed it fails, so a change of the kit cannot leave the side with a reviewer unnoticed.
"""
import os
import re
import sys

sys.dont_write_bytecode = True

from long_account import names_path  # noqa: E402

AGENTS = ("reviewer.md", "expert-reviewer.md")
HEADING = "## Definition of done"
POINTERS = {"analyst.md": " (a review goes to reviewer)"}


def sections(common, listing, target):
    with open(common, encoding="utf-8") as handle:
        text = handle.read()
    with open(listing, encoding="utf-8") as handle:
        text = text.replace("@FOR_THIS_REPO@", handle.read().rstrip("\n"))
    head = "\n" if os.path.exists(target) else "# %s\n\n" % os.path.basename(os.path.dirname(os.path.abspath(target)))
    with open(target, "a", encoding="utf-8") as handle:
        handle.write(head + text)


def cut_review(text):
    """The text without the sentences about review under every definition of done; ValueError when there are none."""
    cut, parts = 0, re.split(r"(?m)^(?=## )", text)
    for i, part in enumerate(parts):
        if not part.startswith(HEADING):
            continue
        lines = []
        for line in part.split("\n"):
            kept = []
            for sentence in re.split(r"(?<=[.:]) (?=[A-Z])", line):
                if not line.startswith("- ") and re.search(r"\breview", sentence, re.I):
                    cut += 1
                else:
                    kept.append(sentence)
            lines.append(" ".join(kept))
        parts[i] = "\n".join(lines)
    if not cut:
        raise ValueError("no sentence about review under a definition of done")
    return "".join(parts)


def rewrite(path, change):
    with open(path, encoding="utf-8") as handle:
        text = handle.read()
    with open(path, "w", encoding="utf-8") as handle:
        handle.write(change(text))


def without(pointer):
    def change(text):
        if pointer not in text:
            raise ValueError("no %r to remove" % pointer)
        return text.replace(pointer, "")
    return change


def no_review(home, repos):
    for name in AGENTS:
        os.remove(os.path.join(home, ".claude", "agents", name))
    for name, pointer in POINTERS.items():
        rewrite(os.path.join(home, ".claude", "agents", name), without(pointer))
    for repo in repos:
        rewrite(os.path.join(repo, "CLAUDE.md"), cut_review)


def named(paths, folders):
    for folder in folders:
        for top, dirs, files in os.walk(folder):
            dirs.sort()
            for name in sorted(files):
                path = os.path.join(top, name)
                if os.path.islink(path):
                    continue
                with open(path, "rb") as handle:
                    data = handle.read()
                if b"\0" not in data and any(names_path(data.decode("utf-8", "replace"), p) for p in paths):
                    return path
    return None


def main(argv):
    try:
        if len(argv) == 4 and argv[0] == "sections":
            sections(*argv[1:])
        elif len(argv) > 2 and argv[0] == "no-review":
            no_review(argv[1], argv[2:])
        elif argv[:1] == ["named"] and "--" in argv:
            cut = argv.index("--")
            found = named(argv[1:cut], argv[cut + 1:])
            if found:
                print(found)
        else:
            print(__doc__, file=sys.stderr)
            return 2
    except (OSError, ValueError) as exc:
        print("long_setup.py: %s" % exc, file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
