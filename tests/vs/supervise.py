"""Stopping validate.py and check.py on a signal. Each calls supervise() before anything else.

In the process that was started supervise() never returns. That one makes a private work folder, starts the script again as a worker
in a process group of its own, with TMPDIR inside that folder, and waits. TERM, INT (Ctrl-C) and HUP are only noted; on one of them it
sends KILL to the worker's group. Either way it then removes the folder (remove() says what that covers) and exits. It never prints, so output that nobody reads cannot
hold it, and a second signal changes nothing. In the worker, and in every script the worker runs, supervise() returns at once: there is
one supervisor for the whole tree.
"""
import os
import shutil
import signal
import subprocess
import sys
import tempfile
import time

MARK = "VS_SUPERVISED"  # in the environment: a supervisor is above


def supervise(prefix):
    if os.environ.get(MARK):
        return
    got = []  # the signals that came in

    def note(signum, frame):
        got.append(signum)

    for s in (signal.SIGTERM, signal.SIGINT, signal.SIGHUP):
        if s != signal.SIGHUP or signal.getsignal(s) != signal.SIG_IGN:  # under nohup HUP stays ignored
            signal.signal(s, note)
    work = tempfile.mkdtemp(prefix=prefix)  # after the handlers: no moment in which a signal leaves it behind
    code = 1
    try:
        if not got:
            flags = subprocess._args_from_interpreter_flags()  # -I, -E and the like hold for the worker too
            worker = subprocess.Popen([sys.executable] + flags + sys.argv, env=dict(os.environ, TMPDIR=work, **{MARK: "1"}),
                                      start_new_session=True)  # a Ctrl-C to our process group does not reach it
            while not got and worker.poll() is None:
                try:
                    worker.wait(0.05)
                except subprocess.TimeoutExpired:
                    pass
            end_group(worker)
            code = worker.returncode if worker.returncode >= 0 else 128 - worker.returncode
    finally:
        remove(work)
    os._exit(128 + got[0] if got else code)  # nothing to flush; Python's shutdown would put the default handlers back


def end_group(worker):
    """KILL to the worker and all it started, again until none is left. 5 seconds at most: where nothing reaps orphans (a container
    without an init) the group never gets empty."""
    # the worker first: a group is not signalled at one instant (macOS), and a worker that sees what it started die reports that
    worker.kill()
    end = time.time() + 5
    while time.time() < end:
        try:
            os.killpg(worker.pid, signal.SIGKILL)
        except ProcessLookupError:
            break
        except PermissionError:  # macOS: only processes that ended and are not reaped yet
            pass
        worker.poll()  # reaps the worker
        time.sleep(0.01)
    worker.wait()


def remove(folder):
    """Removes the folder made above, also when a test changed the permissions in it. Nothing outside it is changed or removed. A
    test that moved the folder away keeps what it moved; a link it put in its place is removed, not followed."""
    tried = set()  # folders in it whose removal was tried a second time

    def again(func, path, error):
        """For what rmtree could not do: a folder in ours gets its permissions back and is removed once more. A file or a link that
        could not be removed goes with its folder, whose own removal fails and comes here after it."""
        # chmod would follow a link, so only a folder that is none. rmtree gives no path outside the folder it was called for
        if path in tried or os.path.islink(path) or not os.path.isdir(path):
            return
        tried.add(path)
        try:
            os.chmod(path, 0o700)
            rmtree(path)
        except OSError:
            pass

    def rmtree(path):
        shutil.rmtree(path, **{"onexc" if sys.version_info >= (3, 12) else "onerror": again})

    for _ in range(50):
        tried.clear()
        try:
            if os.path.islink(folder):
                os.unlink(folder)
            else:
                os.chmod(folder, 0o700)
                rmtree(folder)
        except OSError:
            pass
        if not os.path.lexists(folder):
            return
        time.sleep(0.02)
