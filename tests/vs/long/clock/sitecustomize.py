"""Python imports this as it starts when the folder is on PYTHONPATH, or through the .pth file in the user site-packages
that pinned_clock.py makes. See there.

The modules the pin needs are imported with the folders of PYTHONPATH taken off the path, so that a contextlib.py or a
sqlite3/ of a repo does not stand in for them. That goes for one that was imported before this ran too, by a .pth file of
an installed package. The code of the repo then gets its own, as it would without the pin."""
import os
import sys

FOLDER = os.path.dirname(os.path.abspath(__file__))


def pin():
    whole = sys.path[:]
    given = os.environ.get("PYTHONPATH")
    theirs = {os.path.abspath(path) for path in given.split(os.pathsep)} - {FOLDER} if given else set()
    sys.path[:] = [FOLDER] + [path for path in whole if os.path.abspath(path) not in theirs | {FOLDER}]
    early = {name: sys.modules.pop(name) for name, module in list(sys.modules.items())
             if any(os.path.abspath(getattr(module, "__file__", None) or os.sep).startswith(path + os.sep)
                    for path in theirs)}
    loaded = set(sys.modules)
    try:
        import pinned_clock

        pinned_clock.install_from_env()
    finally:
        sys.path[:] = whole
    for name in set(sys.modules) - loaded:
        top = name.partition(".")[0]
        if top not in ("pinned_clock", "sitecustomize") and any(
                os.path.isfile(os.path.join(path, top + ".py")) or os.path.isfile(os.path.join(path, top, "__init__.py"))
                for path in theirs):
            del sys.modules[name]  # the repo has one of this name: its code gets that one
    sys.modules.update(early)


try:
    pin()
except BaseException as exc:  # Python would say this and carry on, on the clock of the machine
    os.write(2, ("the clock could not be pinned: %r\n" % exc).encode("utf-8", "replace"))
    os._exit(97)  # pinned_clock.FAILED
