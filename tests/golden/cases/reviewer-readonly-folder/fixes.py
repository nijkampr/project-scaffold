"""What prove.py needs for the reviewer-readonly-folder case: the one planted defect and the change that fixes it."""
import os
import shutil
import sys
import tempfile

MAX_BLOCKS = 6

GUARD = (
    "    if not os.access(folder, os.W_OK | os.X_OK):\n"
    "        raise ExportError(\"%s cannot be written\" % folder)\n"
)
COMPARE = (
    "    if _holds(path, text):\n"
    "        return False\n"
)


def fix(root):
    """Move the folder test behind the comparison with the file: the one change that fixes the planted defect."""
    p = os.path.join(root, "src", "shelf", "export.py")
    with open(p, encoding="utf-8") as fh:
        s = fh.read()
    if s.count(GUARD) != 1 or s.count(COMPARE) != 1 or s.index(GUARD) > s.index(COMPARE):
        sys.exit("cannot build the fixed copy: export.py is not the one this case was written for (update fixes.py)")
    s = s.replace(GUARD, "").replace(COMPARE, COMPARE + GUARD)
    with open(p, "w", encoding="utf-8") as fh:
        fh.write(s)


def modes_work():
    """False when a folder marked read-only can still be written (root, or a file system without modes)."""
    d = tempfile.mkdtemp(prefix="golden-modes.")
    try:
        os.chmod(d, 0o555)
        return not os.access(d, os.W_OK | os.X_OK)
    finally:
        os.chmod(d, 0o755)
        shutil.rmtree(d, ignore_errors=True)


def precheck():
    """A message when the case cannot be checked on this machine, else None."""
    if not modes_work():
        return ("this machine lets a folder marked read-only be written (running as root, or a file system without modes), "
                "so the case cannot tell a refused folder from a writable one: run it as a normal user on a normal disk")


FIXES = [("the folder test comes before the comparison", fix)]
