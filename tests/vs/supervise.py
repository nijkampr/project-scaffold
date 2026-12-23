"""Stopping validate.py and check.py on a signal. Each calls supervise() before anything else.

In the process that was started supervise() never returns. That one makes a private work folder, starts the script again as a worker
in a process group of its own, with TMPDIR inside that folder, and waits. TERM, INT (Ctrl-C) and HUP are only noted; on one of them it
sends KILL to the worker's group. Either way it then removes the folder and exits. It never prints, so output that nobody reads cannot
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
            worker = subprocess.Popen([sys.executable] + sys.argv, env=dict(os.environ, TMPDIR=work, **{MARK: "1"}),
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
    for _ in range(50):
        # a test that was killed can leave a folder nobody may read
        for d, subs, _ in os.walk(folder):
            for x in subs:
                p = os.path.join(d, x)
                if not os.path.islink(p):
                    try:
                        os.chmod(p, 0o700)
                    except OSError:
                        pass
        shutil.rmtree(folder, ignore_errors=True)
        if not os.path.lexists(folder):
            return
        time.sleep(0.02)
