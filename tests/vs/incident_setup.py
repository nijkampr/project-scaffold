#!/usr/bin/env python3
"""Changes to a built setup of the investigation task. Used by run-incident.sh.

    incident_setup.py sections COMMON LIST CLAUDE.md          appends the kit sections of one repo
    incident_setup.py no-review HOME WORKSPACE REPO...        takes the reviewer out of a kit setup

no-review removes the two reviewer agents and, in the definition of done of each repo, every sentence that names a review.
Nothing else changes.
"""
import os
import re
import sys

sys.dont_write_bytecode = True

AGENTS = ("reviewer.md", "expert-reviewer.md")
HEADING = "## Definition of done"


def sections(common, listing, target):
    with open(common, encoding="utf-8") as handle:
        text = handle.read()
    with open(listing, encoding="utf-8") as handle:
        text = text.replace("@FOR_THIS_REPO@", handle.read().rstrip("\n"))
    if os.path.exists(target):
        head = "\n"
    else:
        head = "# %s\n\n" % os.path.basename(os.path.dirname(os.path.abspath(target)))
    with open(target, "a", encoding="utf-8") as handle:
        handle.write(head + text)


def cut_review(text):
    """The text without the sentences about review in the definition of done; ValueError when there are none."""
    start = text.index(HEADING)
    end = text.find("\n## ", start + len(HEADING))
    end = len(text) if end < 0 else end
    lines, cut = [], 0
    for line in text[start:end].split("\n"):
        kept = []
        for sentence in re.split(r"(?<=[.:]) (?=[A-Z])", line):
            if not line.startswith("- ") and re.search(r"\breview", sentence, re.I):
                cut += 1
            else:
                kept.append(sentence)
        lines.append(" ".join(kept))
    if not cut:
        raise ValueError("no sentence about review in the definition of done")
    return text[:start] + "\n".join(lines) + text[end:]


def no_review(home, workspace, repos):
    for name in AGENTS:
        os.remove(os.path.join(home, ".claude", "agents", name))
    for repo in repos:
        path = os.path.join(workspace, repo, "CLAUDE.md")
        with open(path, encoding="utf-8") as handle:
            text = handle.read()
        with open(path, "w", encoding="utf-8") as handle:
            handle.write(cut_review(text))


def main(argv):
    try:
        if len(argv) == 4 and argv[0] == "sections":
            sections(*argv[1:])
        elif len(argv) > 3 and argv[0] == "no-review":
            no_review(argv[1], argv[2], argv[3:])
        else:
            print(__doc__, file=sys.stderr)
            return 2
    except (OSError, ValueError) as exc:
        print("incident_setup.py: %s" % exc, file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
