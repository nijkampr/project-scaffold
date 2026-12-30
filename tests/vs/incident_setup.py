#!/usr/bin/env python3
"""Changes to a built setup of the investigation task. Used by run-incident.sh.

    incident_setup.py sections COMMON LIST CLAUDE.md          appends the kit sections of one repo
    incident_setup.py no-review HOME WORKSPACE REPO...        takes the reviewer out of a kit setup
    incident_setup.py rule TEMPLATE COMMON CLAUDE.md...       adds the rule about damaged data, alone, to a plain setup
    incident_setup.py next TEXT HOME WORKSPACE REPO...        adds the two candidate rules of TEXT to a kit setup

no-review removes the two reviewer agents and, in the definition of done of each repo, every sentence that names a review.
Nothing else changes.

rule takes the one paragraph of TEMPLATE that begins with RULE_START, and the heading it stands under in COMMON, the kit
sections of the task. It fails when either file does not hold the paragraph exactly once, when the two paragraphs differ (the
kit side would carry other rule text than this setup), or when COMMON has no heading above it.
A file that is there gets the heading and the paragraph after an empty line, a new file holds them alone.

next takes the two sections of TEXT (incident/kit-next.md), heading included: the one under REVIEW_SECTION goes to the end of
both reviewer agents, the one under TICKET_SECTION to the end of the CLAUDE.md of every repo. It fails, and writes nothing,
when TEXT lacks a section, when a file to extend is missing, or when a file has the heading over other text. A file that
already ends in the section is left as it is.
"""
import os
import re
import sys

sys.dont_write_bytecode = True

AGENTS = ("reviewer.md", "expert-reviewer.md")
HEADING = "## Definition of done"
RULE_START = "A fix of a fault is done only when what it already damaged"
REVIEW_SECTION = "## Probe what you doubt"
TICKET_SECTION = "## Check the ticket against the real thing"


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


def paragraphs(path):
    """The paragraphs of a file and where the one that begins with RULE_START is; ValueError unless there is exactly one."""
    with open(path, encoding="utf-8") as handle:
        blocks = [b.strip("\n") for b in re.split(r"\n\s*\n", handle.read())]
    found = [i for i, block in enumerate(blocks) if block.startswith(RULE_START)]
    if len(found) != 1:
        raise ValueError("%s: found %d paragraphs that begin with %r, wanted 1" % (path, len(found), RULE_START))
    return blocks, found[0]


def rule(template, common, targets):
    blocks, at = paragraphs(template)
    text = blocks[at]
    blocks, at = paragraphs(common)
    if blocks[at] != text:
        raise ValueError("%s: the paragraph differs from the one in %s, so the kit side would not match" % (common, template))
    headings = [block.split("\n")[0] for block in blocks[:at] if block.startswith("## ")]
    if not headings:
        raise ValueError("%s: no heading above the paragraph that begins with %r" % (common, RULE_START))
    for target in targets:
        head = "\n" if os.path.exists(target) else ""
        with open(target, "a", encoding="utf-8") as handle:
            handle.write("%s%s\n\n%s\n" % (head, headings[-1], text))


def section(path, heading):
    """The section of TEXT under heading, the heading included; ValueError unless it is there once and holds text."""
    with open(path, encoding="utf-8") as handle:
        blocks = re.split(r"(?m)^(?=## )", handle.read())
    found = [block.rstrip("\n") for block in blocks if block.split("\n")[0] == heading]
    if len(found) != 1 or not found[0][len(heading):].strip():
        raise ValueError("%s: wanted one section %r with text in it" % (path, heading))
    return found[0]


def candidates(text, home, workspace, repos):
    review, ticket = section(text, REVIEW_SECTION), section(text, TICKET_SECTION)
    targets = [(os.path.join(home, ".claude", "agents", name), REVIEW_SECTION, review) for name in AGENTS]
    targets += [(os.path.join(workspace, repo, "CLAUDE.md"), TICKET_SECTION, ticket) for repo in repos]
    todo = []
    for path, heading, added in targets:  # every file is read before one is written: all of them or none
        with open(path, encoding="utf-8") as handle:
            old = handle.read()
        if heading not in old.split("\n"):
            todo.append((path, "%s\n%s\n" % ("" if old.endswith("\n") else "\n", added)))
        elif not old.endswith("\n%s\n" % added):
            raise ValueError("%s: it has the heading %r already, over other text" % (path, heading))
    for path, added in todo:
        with open(path, "a", encoding="utf-8") as handle:
            handle.write(added)


def main(argv):
    try:
        if len(argv) == 4 and argv[0] == "sections":
            sections(*argv[1:])
        elif len(argv) > 3 and argv[0] == "no-review":
            no_review(argv[1], argv[2], argv[3:])
        elif len(argv) > 3 and argv[0] == "rule":
            rule(argv[1], argv[2], argv[3:])
        elif len(argv) > 4 and argv[0] == "next":
            candidates(argv[1], argv[2], argv[3], argv[4:])
        else:
            print(__doc__, file=sys.stderr)
            return 2
    except (OSError, ValueError) as exc:
        print("incident_setup.py: %s" % exc, file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
