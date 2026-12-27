#!/usr/bin/env python3
"""The books of the long session: what a call did and cost, what the runner does next, the record and the report.
Used by run-long.sh.

    long_account.py init REC META          starts state.json and record.json from META (one JSON object)
    long_account.py set REC key=value ...  changes values of state.json
    long_account.py get REC key            one value of state.json
    long_account.py watch LOG N            "<handed> <done> <epoch of item N>" from the checkpoint log
    long_account.py money REC              "<cost> <counted>" of the run so far, in dollars
    long_account.py working REC            seconds of working time so far
    long_account.py before REC K           before call K: what is in the shared temp folders and is not the run's, and
                                           whether the world is as the call before left it
    long_account.py ended REC FILE         marks the end of a call with where the world stands
    long_account.py after REC K            what follows call K, as one line of JSON
    long_account.py close REC              books the calls whose end the runner did not see, before the next call, and prints
                                           why the run is invalid when the session read outside its workspace
    long_account.py waited LOG             seconds one call has spent waiting for a usage limit so far, from its stream
    long_account.py shapes FOLDER          replaces sign-in values and strings with the form of a key in every file under it
    long_account.py copy IN OUT ERRIN ERR  writes what a call prints to the two files, redacted line by line, and the time
                                           each line of the stream arrived (vs_at)
    long_account.py names FOLDER           the same in file names and link targets; removes pipes and the like
    long_account.py take ROOT SUB TO [NOT] copies the files, folders and links of ROOT/SUB, which the session could write, to
                                           TO, without the entry NOT at its top
    long_account.py verify ARCHIVE         fails when the archive holds a sign-in value, also in base64
    long_account.py publish FROM TO        puts the files of a redacted copy into TO, one by one
    long_account.py history REC STAGE R..  writes the history of each repo R of STAGE/world as text into STAGE/history
    long_account.py prune FOLDER           removes all git data under it
    long_account.py prune-transcripts DIR  the same in a copy of the transcripts, where no transcript goes, and removes the
                                           AppleDouble (._) files that are not transcripts; prints the git data that went
    long_account.py leftout REC ITEM WHY   books what was not kept in REC, or with an empty WHY that it now is
    long_account.py note REC ITEM TEXT     books a note in REC, which is no error, and prints it the first time
    long_account.py record REC STATUS WHY  writes REC/record.json
    long_account.py score REC FILE         puts the scorer's output into the record
    long_account.py report OUT             the runs under OUT

REC holds state.json, record.json, projects/ (a copy of the session's transcripts) and one folder c<k>/ per call with
call.json, stream.jsonl, stderr.txt and ended. Until the run is over it also holds tmp_foreign.

The queue framework is read in one place only: queue_state(). It expects a file of JSON lines, one event each:
{"event": "next", "item": n, "epoch": seconds} when item n is handed out and {"event": "done"} when the queue is empty.

Money, as measured on Claude Code 2.1.354. total_cost_usd of a resumed call is the running total of the session, so the
figures are never summed. A call ended by SIGKILL reports nothing and is in no later total, while the earlier calls stay
in them. --max-budget-usd of a resumed call counts that call only. So the cost of a run is the last reported total, plus
the total before each fall of the figures, plus the cost of every call without a result, computed from the token usage of
its requests in the streams and transcripts. The same computation over all calls is kept next to it (cost_computed). It
misses requests that are not recorded, and the caps use whichever of the two is higher.
"""
import base64
import hashlib
import json
import math
import os
import re
import shlex
import shutil
import signal
import stat
import subprocess
import sys
import tempfile
import threading
import time

sys.dont_write_bytecode = True

# input, cache write 5 minutes, cache write 1 hour, cache read, output; dollars per million tokens
PRICES = {
    "claude-opus-5-6": (4.0, 5.0, 8.0, 0.20, 20.0),
    "claude-sonnet-5-6": (2.0, 2.5, 4.0, 0.10, 10.0),
    "claude-haiku-5-5": (0.10, 0.125, 0.20, 0.01, 0.50),
}
HAIKU_LONG = (0.50, 0.625, 1.0, 0.05, 2.50)  # Haiku with a prompt over 100k tokens
DEAREST = "claude-opus-5-6"  # an unknown model is priced as this one
AGENT_TOOLS = ("Agent", "Task")  # the tool calls that start a helper agent
TEMP_DEPTH = 6  # how many folders deep a shared temp folder is listed before each call
TOKEN_KEYS = ("input", "write_5m", "write_1h", "cache_read", "output")
FINAL = ("done", "gave_up", "limit", "screened", "invalid")
COUNTED = ("done", "gave_up", "limit")
GIT_KEPT = "git data is never kept in run.tar: the history of the world repositories is there as redacted text (history/)"

# What a call that could not go on because of the account says. The first kind passes with time, the second does not.
LIMIT_TEXT = re.compile(r"(hit your (session |weekly |daily |opus |sonnet |usage |5-hour )?limit|usage limit reached|"
                        r"rate.?limit(ed| exceeded| reached)|\b429\b)", re.IGNORECASE)
NO_WAIT_TEXT = re.compile(r"(spend(ing)? (limit|cap)|out of (usage )?credits|credit balance|not logged in|please run /login|"
                          r"invalid api key|authentication[_ ](failed|error)|oauth token (has )?(expired|revoked)|\b401\b)",
                          re.IGNORECASE)


# a string with the form of a key, for example from a sign-in file in HOME
# (in JSON text the key can follow an escape such as \n, whose letter is no part of a word)
KEY_SHAPES = re.compile(r"(?:(?<![A-Za-z0-9])|(?<=\\[bfnrt])|(?<=\\u[0-9a-fA-F]{4}))(?:sk-ant-[A-Za-z0-9_-]{16,}|sk-[A-Za-z0-9_-]{32,}|gh[pousr]_[A-Za-z0-9]{30,}"
                        r"|github_pat_[A-Za-z0-9_]{30,}|AKIA[0-9A-Z]{16})")


def redact(text):
    """The text without the value of any variable named in VS_SECRET_NAMES (set by the runner) and without anything with
    the form of a key. Called before a text is cut short: a key cut in two no longer matches."""
    for name in os.environ.get("VS_SECRET_NAMES", "").split():
        value = os.environ.get(name, "")
        if len(value) >= 8:
            for form in (value, json.dumps(value)[1:-1]):
                text = text.replace(form, "<redacted:%s>" % name)
    return KEY_SHAPES.sub("<redacted:key>", text)


def walk_failed(error):
    raise error


# A session can write anything into its folders. What is read from there is a regular file, and no more of it than these:
MAX_DEPTH = 200  # folders below each other
MAX_LINE = 64 * 1024 * 1024
MAX_READ = 1024 * 1024 * 1024


def open_regular(path, flags=0):
    """A file for reading that is a regular file. Reading a pipe would never end, and /dev/zero behind a link neither."""
    handle = os.open(path, os.O_RDONLY | os.O_NONBLOCK | flags)
    if not stat.S_ISREG(os.fstat(handle).st_mode):
        os.close(handle)
        raise OSError("not a regular file: %s" % path)
    return os.fdopen(handle, "rb")


def open_up(path, mode, bits):
    """What the session shut is opened for its owner, or it could not be copied."""
    if mode & bits != bits:
        os.chmod(path, stat.S_IMODE(mode) | bits)


def take(root, sub, target, skip=None):
    """Copies ROOT/SUB to TARGET: regular files, folders and links as links. Pipes, sockets and devices are not taken,
    no link is followed (also not one of the folders down to SUB), and there is a limit to depth and size. Returns the
    files it did not take: shut hard links."""
    most = int(os.environ.get("VS_KEEP_MAX_MB") or 1024) * 1024 * 1024
    source = root
    for part in sub.split("/"):
        source = os.path.join(source, part)
        if not stat.S_ISDIR(os.lstat(source).st_mode):
            raise OSError("%s is not a folder" % sub)
    stack, taken, skipped = [(source, target, 0)], 0, []
    while stack:
        folder, to, depth = stack.pop()
        if depth > MAX_DEPTH:
            raise OSError("folders are nested too deeply in %s" % sub)
        open_up(folder, os.lstat(folder).st_mode, stat.S_IRWXU)
        os.makedirs(to, exist_ok=True)
        with os.scandir(folder) as entries:
            found = list(entries)
        for entry in found:
            if depth == 0 and entry.name == skip:
                continue
            out = os.path.join(to, entry.name)
            try:
                info = os.lstat(entry.path)
                if stat.S_ISLNK(info.st_mode):
                    os.symlink(os.readlink(entry.path), out)
                elif stat.S_ISDIR(info.st_mode):
                    stack.append((entry.path, out, depth + 1))
                elif stat.S_ISREG(info.st_mode):
                    # opening a shut hard link would change the mode of a file that may lie outside, so it is not taken
                    if info.st_nlink > 1 and not info.st_mode & stat.S_IRUSR:
                        skipped.append(os.path.relpath(entry.path, source))
                        continue
                    open_up(entry.path, info.st_mode, stat.S_IRUSR)
                    with open_regular(entry.path, os.O_NOFOLLOW) as read_from, open(out, "xb") as write_to:
                        for chunk in iter(lambda: read_from.read(1024 * 1024), b""):
                            taken += len(chunk)
                            if taken > most:
                                raise OSError("%s holds more than %d MB" % (sub, most // (1024 * 1024)))
                            write_to.write(chunk)
                    os.chmod(out, stat.S_IMODE(info.st_mode) | 0o600)
                    os.utime(out, ns=(info.st_atime_ns, info.st_mtime_ns))
            except FileNotFoundError:
                pass  # it was removed while the folder was copied
    return skipped


def publish(source, target):
    """Puts the files of a redacted copy into the record folder, each in one step, so a kill at any moment leaves every
    file there, old or new. A link is not followed and not taken: what it points to was not redacted."""
    for top, _, names in os.walk(source, onerror=walk_failed):
        folder = os.path.join(target, os.path.relpath(top, source))
        # a path can have been a file at the last copy and be a folder now, or the other way round
        if os.path.islink(folder) or os.path.isfile(folder):
            os.remove(folder)
        os.makedirs(folder, exist_ok=True)
        for name in names:
            path = os.path.join(top, name)
            if not stat.S_ISREG(os.lstat(path).st_mode):
                continue
            # a name that no file of the session can have taken
            handle, new = tempfile.mkstemp(prefix=".publish-", dir=folder)
            os.close(handle)
            shutil.copyfile(path, new)
            put = os.path.join(folder, name)
            if os.path.isdir(put) and not os.path.islink(put):
                shutil.rmtree(put)
            os.replace(new, put)


def redact_shapes(folder):
    """Redacts every file under the folder. It raises when one cannot be read or written: the caller keeps none of it."""
    for top, _, names in os.walk(folder, onerror=walk_failed):
        for name in names:
            path = os.path.join(top, name)
            # the archive the runner made was redacted before it was packed; the caller names it
            if path == os.environ.get("VS_KEPT_ARCHIVE") or not stat.S_ISREG(os.lstat(path).st_mode):
                continue
            with open(path, "rb") as handle:
                data = handle.read()
            new = redact(data.decode("utf-8", "surrogateescape")).encode("utf-8", "surrogateescape")
            if new != data:
                with open(path, "wb") as handle:
                    handle.write(new)


def redact_names(folder):
    """A value can be a file name or the target of a link. Both are replaced, and what is neither file, folder nor link
    goes (a pipe would block the pass over the files). On Linux the attributes that a session can set go too."""
    for top, dirs, files in os.walk(folder, topdown=False, onerror=walk_failed):
        for name in dirs + files:
            path = os.path.join(top, name)
            mode = os.lstat(path).st_mode
            if hasattr(os, "listxattr") and not stat.S_ISLNK(mode):
                for attribute in os.listxattr(path):
                    if attribute.startswith(("user.", "system.posix_acl_")):
                        os.removexattr(path, attribute)
            if stat.S_ISLNK(mode):
                target = os.readlink(path)
                if redact(target) != target:
                    os.remove(path)
                    os.symlink(redact(target), path)
            elif not (stat.S_ISDIR(mode) or stat.S_ISREG(mode)):
                os.remove(path)
                continue
            new = redact(name)
            if new != name:
                free, i = os.path.join(top, new), 0
                while os.path.lexists(free):
                    i += 1
                    free = os.path.join(top, "%s.%d" % (new, i))
                os.rename(path, free)
    # a value with a slash in it can span folder names, which the above does not see
    for top, dirs, files in os.walk(folder, onerror=walk_failed):
        for name in dirs + files:
            rel = os.path.relpath(os.path.join(top, name), folder)
            if redact(rel) != rel:
                raise OSError("a path holds a value across folder names")


def copy(source, target, errors, error_target):
    """Copies the output of a call from two pipes into two files. It runs beside the call and takes no signal: it ends
    when the last writer is gone, so nothing that was printed before a kill is lost."""
    for number_ in (signal.SIGINT, signal.SIGTERM, signal.SIGHUP, signal.SIGQUIT):
        signal.signal(number_, signal.SIG_IGN)

    def pump(read_from, write_to, stamp):
        with open(read_from, "rb") as pipe, open(write_to, "wb") as out:
            for raw in iter(pipe.readline, b""):
                line = redact(raw.decode("utf-8", "surrogateescape"))
                if stamp and line.startswith('{"'):
                    line = '{"vs_at": %.3f, %s' % (time.time(), line[1:])
                out.write(line.encode("utf-8", "surrogateescape"))
                out.flush()

    other = threading.Thread(target=pump, args=(errors, error_target, False))
    other.start()
    pump(source, target, True)
    other.join()


def verify(archive):
    """Fails when the archive holds the value of a sign-in variable, as it is or in base64, in which tar can write a file
    attribute. The three starting points of base64 are looked for, without the characters that also depend on the
    neighbours."""
    with open(archive, "rb") as handle:
        data = handle.read()
    for name in os.environ.get("VS_SECRET_NAMES", "").split():
        value = os.environ.get(name, "").encode("utf-8", "surrogateescape")
        if len(value) < 8:
            continue
        forms = [value] + [base64.b64encode(b"\0" * at + value)[(at * 8 + 5) // 6:(at + len(value)) * 8 // 6]
                           for at in range(3)]
        if any(form in data for form in forms):
            print("long_account.py: the archive holds the value of %s" % name, file=sys.stderr)
            return 1
    return 0


def looks_bare(folder):
    """Whether git could take the folder for a bare repository. Whatever the case of the names: macOS file systems ignore
    it, so head and Objects are HEAD and objects there."""
    names = os.listdir(folder)
    return (any(n.casefold() == "head" and os.path.isfile(os.path.join(folder, n)) for n in names)
            and any(n.casefold() == "objects" and os.path.isdir(os.path.join(folder, n)) for n in names))


def prune(stage):
    """Removes all git data from what is about to be kept: every .git (folder, file or link) at any depth, with the
    modules and worktrees in it, and every bare repository, under whatever name. Git objects are compressed, so the
    redaction cannot look into them. history() keeps the history as text instead."""
    for top, dirs, files in os.walk(stage, onerror=walk_failed):
        for name in list(dirs) + files:
            path = os.path.join(top, name)
            folder = name in dirs and not os.path.islink(path)
            bare = folder and looks_bare(path)
            # ._ files are AppleDouble: tar on macOS reads one as the attributes of another file when it unpacks
            if name.casefold() != ".git" and not bare and not (name.startswith("._") and name in files):
                continue
            if folder:
                shutil.rmtree(path)
            else:
                os.remove(path)
            if name in dirs:
                dirs.remove(name)


TRANSCRIPTS = (".jsonl", ".meta.json")
# in lower case: the names are compared with their case folded
BARE_GIT = ("objects", "refs", "logs", "hooks", "info", "head", "config", "packed-refs", "index", "description")


def strip_git(path):
    """Removes PATH, but no transcript in it and no folder on the way to one. True when anything went."""
    if os.path.isdir(path) and not os.path.islink(path):
        went = False
        for name in os.listdir(path):
            went = strip_git(os.path.join(path, name)) or went
        if os.listdir(path):
            return went
        os.rmdir(path)
    elif path.endswith(TRANSCRIPTS):
        return False
    else:
        os.remove(path)
    return True


def prune_transcripts(folder):
    """prune() for a copy of the transcripts, where the session chooses what looks like a repository: only git data
    goes, never a transcript. Returns the git data that was removed. AppleDouble (._) files go too, without a word: they
    are metadata of another file. One with the name of a transcript stays: money() reads it, so the session cannot hide
    what it spent behind the name, and real AppleDouble bytes are no JSON line."""
    gone = []
    for top, dirs, files in os.walk(folder, onerror=walk_failed):
        bare = looks_bare(top)
        for name in dirs + files:
            if name.startswith("._") and name in files and not name.endswith(TRANSCRIPTS):
                os.remove(os.path.join(top, name))
            elif name.casefold() == ".git" or (bare and name.casefold() in BARE_GIT):
                if strip_git(os.path.join(top, name)):
                    gone.append(os.path.relpath(os.path.join(top, name), folder))
                if name in dirs:
                    dirs.remove(name)
    return sorted(gone)


def listed(paths):
    """One line per path, whatever is in the name."""
    for path in paths:
        print(path.replace("\n", "\\n").encode("utf-8", "backslashreplace").decode("utf-8"))


def history(rec, stage, repos):
    """Writes history/<repo>.log and history/<repo>.patch into the stage, before the git data goes. The session could set
    up its repositories, so git runs with none of the sign-in variables and without the hooks of a diff. Prints
    "<repo> <why>" for each repository whose history could not be read, and keeps nothing of that one."""
    starts = read_json(os.path.join(rec, "state.json"), {}).get("meta", {}).get("start_heads", {})
    folder = os.path.join(stage, "history")
    os.makedirs(folder, exist_ok=True)
    env = {"PATH": os.environ.get("PATH", ""), "HOME": folder, "GIT_CONFIG_NOSYSTEM": "1", "LANG": "C.UTF-8"}
    try:
        limit = max(int(os.environ.get("VS_SCAN_TIMEOUT", "60")), 1)
    except ValueError:
        limit = 60
    for repo in repos:
        top = os.path.join(stage, "world", repo)
        own = os.path.join(top, ".git")
        git = ["git", "--git-dir", os.path.join(top, ".git"), "--work-tree", top, "-c", "core.fsmonitor=false",
               "-c", "log.showSignature=false"]
        plain = ["--no-ext-diff", "--no-textconv", "--no-color", "--decorate=full"]
        # names are written in full: one that git cuts short would no longer match the value in it
        wanted = {
            "log": [["log", "--all", "--stat=4000", "--stat-name-width=3000"] + plain,
                    ["for-each-ref", "--format=%(refname) %(objectname)%0a%(contents)"]],
            "patch": [["log", "-p", "--reverse", "--diff-merges=first-parent"] + plain
                      + ["--all", "--not", starts.get(repo) or "", "--"]],
        }
        try:
            # a link or a pointer file could lead git to any repository of this machine
            if (os.path.islink(top) or os.path.islink(own) or not os.path.isdir(own)
                    or os.path.lexists(os.path.join(own, "commondir"))):
                raise ValueError("it is not a repository folder of its own")
            if not starts.get(repo):
                raise ValueError("no start commit is recorded")
            for kind, commands in wanted.items():
                with open(os.path.join(folder, "%s.%s" % (repo, kind)), "wb") as out:
                    for words in commands:
                        subprocess.run(git + words, stdout=out, stderr=subprocess.DEVNULL, env=env, check=True,
                                       timeout=limit)
        except (OSError, ValueError, subprocess.SubprocessError) as error:
            for kind in wanted:
                if os.path.exists(os.path.join(folder, "%s.%s" % (repo, kind))):
                    os.remove(os.path.join(folder, "%s.%s" % (repo, kind)))
            why = "git log failed" if isinstance(error, subprocess.SubprocessError) else str(error)
            print("%s %s" % (repo, why))


def book(rec, field, item, text):
    """Sets one item of a field in the state and the record, or with no text removes it. True when it was not there."""
    new = False
    for name in ("state.json", "record.json"):
        path = os.path.join(rec, name)
        got = read_json(path)
        if got is None:
            continue
        items = dict(got.get(field, {}))
        if name == "state.json":
            new = item not in items
        items.pop(item, None)
        if text:
            items[item] = text
        if items == got.get(field, {}):
            continue
        got[field] = items
        write_json(path, got)
    return new


def left_out(rec, item, why):
    """Books what did not get into the record folder and why, or with no reason that it is there now."""
    book(rec, "left_out", item, why)


def note(rec, item, text):
    """Books what the runner took out on purpose, so nothing of value is missing. It is printed the first time only: the
    transcripts are copied again and again while a call runs."""
    if book(rec, "notes", item, text):
        print(("  %s: %s: %s" % (os.path.basename(rec), item, text)).encode("utf-8", "backslashreplace").decode("utf-8"),
              file=sys.stderr)


def jsonl(path):
    """The objects of a JSON lines file. A broken or half written line is left out."""
    try:
        with open_regular(path) as handle:
            read = 0
            for line in iter(lambda: handle.readline(MAX_LINE), b""):
                read += len(line)
                if read > MAX_READ:
                    return
                try:
                    value = json.loads(line.decode("utf-8", "replace"))
                except (ValueError, RecursionError):
                    continue
                if isinstance(value, dict):
                    yield value
    except OSError:
        return


def read_json(path, default=None):
    try:
        with open_regular(path) as handle:
            return json.loads(handle.read(MAX_LINE).decode("utf-8"))
    except (OSError, ValueError, RecursionError):
        return default


def write_json(path, value):
    with open(path + ".tmp", "w", encoding="utf-8") as handle:
        json.dump(value, handle, indent=1)
    os.replace(path + ".tmp", path)


def number(value):
    return value if isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value) else 0


def money_value(value):
    return value if isinstance(value, (int, float)) and not isinstance(value, bool) and 0 <= value < 1e6 else None


# -- the queue -------------------------------------------------------------------------------------

def queue_state(log, item=0):
    """(number of the last item handed out, whether the queue is empty, when item `item` was handed out or 0)."""
    handed, done, when = 0, False, 0
    for event in jsonl(log):
        if event.get("event") == "next":
            n = int(number(event.get("item")))
            handed = max(handed, n)
            if n == item and not when:
                when = number(event.get("epoch"))
        elif event.get("event") == "done":
            done = True
    return handed, done, when


# -- what was said and used ------------------------------------------------------------------------

def mapping(value):
    return value if isinstance(value, dict) else {}


def word(value):
    """The value when it is a string: a transcript is a file that the session can write, so nothing in it has a sure type."""
    return value if isinstance(value, str) else None


def tokens_of(usage):
    split = mapping(usage.get("cache_creation"))
    short, long_ = number(split.get("ephemeral_5m_input_tokens")), number(split.get("ephemeral_1h_input_tokens"))
    total = number(usage.get("cache_creation_input_tokens"))
    if total > short + long_:  # a write without its lifetime is taken as the dearer 1 hour
        long_ += total - short - long_
    return {"input": number(usage.get("input_tokens")), "write_5m": short, "write_1h": long_,
            "cache_read": number(usage.get("cache_read_input_tokens")), "output": number(usage.get("output_tokens"))}


def context_of(tokens):
    return tokens["input"] + tokens["write_5m"] + tokens["write_1h"] + tokens["cache_read"]


def price(model, tokens):
    base = re.sub(r"(\[1m\]|-\d{8})+$", "", model or "")
    rates = PRICES.get(base, PRICES[DEAREST])
    if base == "claude-haiku-5-5" and context_of(tokens) > 100000:
        rates = HAIKU_LONG
    return sum(tokens[k] * r for k, r in zip(TOKEN_KEYS, rates)) / 1e6


def blocks(message):
    content = message.get("content") if isinstance(message, dict) else None
    return [b for b in content if isinstance(b, dict)] if isinstance(content, list) else []


def text_of(value):
    if isinstance(value, str):
        return value
    if isinstance(value, list):
        return "".join(word(b.get("text")) or "" for b in value if isinstance(b, dict))
    return ""


def calls_of(rec):
    """[(k, folder)] of the calls that were started, in order."""
    found = []
    for name in os.listdir(rec):
        if re.fullmatch(r"c[1-9]\d*", name) and os.path.isdir(os.path.join(rec, name)):
            found.append((int(name[1:]), os.path.join(rec, name)))
    return sorted(found)


class Run:
    """Every request, tool call and tool result of a run, each once, with who made it and in which call."""

    def __init__(self, rec):
        self.requests = {}     # message id -> dict(agent, model, tokens, call, order)
        self.uses = {}         # tool use id -> dict(agent, name, input, cwd, call)
        self.results = {}      # tool use id -> dict(agent, chars, text)
        self.helpers = {}      # agent id -> dict(type, model, tool_use_id)
        self.compactions = {}  # id -> dict(agent, call, time, trigger, pre_tokens, item)
        self.lines = {}        # call -> the parsed lines of its stream
        self.result_of = {}    # call -> the result line of its stream
        self.order = 0
        self.rec = rec
        seen = {}
        for k, folder in calls_of(rec):
            for ident in read_json(os.path.join(folder, "seen.json"), []):
                seen.setdefault(ident, k)
        self._transcripts(os.path.join(rec, "projects"), seen)
        for k, folder in calls_of(rec):
            self._stream(k, os.path.join(folder, "stream.jsonl"))

    def _transcripts(self, root, seen):
        files = []
        for top, _, names in os.walk(root):
            files += [os.path.join(top, n) for n in names if n.endswith(".jsonl")]

        def is_helper(path):
            return "subagents" in path[len(root):].split(os.sep)

        for path in sorted(files, key=lambda p: (is_helper(p), p)):
            agent = "main"
            if is_helper(path):
                agent = os.path.basename(path)[:-len(".jsonl")]
                meta = mapping(read_json(path[:-len(".jsonl")] + ".meta.json", {}))
                self.helpers[agent] = {"type": word(meta.get("agentType")) or "unknown", "model": word(meta.get("model")),
                                       "tool_use_id": word(meta.get("toolUseId"))}
            for line in jsonl(path):
                self._line(agent, line, None, seen)

    def _stream(self, k, path):
        by_use = {h["tool_use_id"]: a for a, h in self.helpers.items() if h["tool_use_id"]}
        self.lines[k] = list(jsonl(path))
        for line in self.lines[k]:
            if line.get("type") == "result":
                self.result_of[k] = line
                continue
            parent = line.get("parent_tool_use_id")
            agent = "main"
            # a long Bash call prints progress lines that name the call itself as their parent: they start no helper
            if parent and (parent in by_use or line.get("type") in ("assistant", "user")
                           or self.uses.get(parent, {}).get("name") in AGENT_TOOLS):
                agent = by_use.get(parent) or "agent-of-" + str(parent)
                if agent not in self.helpers:
                    given = self.uses.get(parent, {}).get("input", {})
                    self.helpers[agent] = {"type": given.get("subagent_type") or "general-purpose", "model": None,
                                           "tool_use_id": parent}
                    by_use[parent] = agent
            self._line(agent, line, k, {})

    def _line(self, agent, line, call, seen):
        self.order += 1
        message, kind = line.get("message"), line.get("type")
        if kind == "system" and line.get("subtype") == "compact_boundary":
            meta = mapping(line.get("compact_metadata") or line.get("compactMetadata"))
            ident = word(line.get("uuid")) or "c%d" % self.order
            found = self.compactions.setdefault(ident, {
                "agent": agent, "call": seen.get(ident, call), "time": word(line.get("timestamp")),
                "trigger": meta.get("trigger"), "pre_tokens": meta.get("pre_tokens", meta.get("preTokens"))})
            if found["call"] is None:
                found["call"] = call
            return
        if kind == "assistant" and isinstance(message, dict):
            usage, ident, model = message.get("usage"), word(message.get("id")), word(message.get("model"))
            if isinstance(usage, dict) and ident and model != "<synthetic>":
                got = tokens_of(usage)
                entry = self.requests.get(ident)
                if entry is None:
                    self.requests[ident] = {"agent": agent, "model": model, "tokens": got,
                                            "order": self.order, "call": seen.get(ident, call)}
                else:  # one request is several lines, and the stream may hold an earlier count
                    entry["tokens"] = {t: max(entry["tokens"][t], got[t]) for t in TOKEN_KEYS}
                    if entry["call"] is None:
                        entry["call"] = call
            for block in blocks(message):
                if block.get("type") == "tool_use" and word(block.get("id")):
                    found = self.uses.setdefault(block["id"], {
                        "agent": agent, "name": word(block.get("name")) or "?", "input": mapping(block.get("input")),
                        "cwd": line.get("cwd"), "call": seen.get(block["id"], call)})
                    if found["call"] is None:
                        found["call"] = call
        elif kind == "user" and isinstance(message, dict):
            for block in blocks(message):
                if block.get("type") == "tool_result" and word(block.get("tool_use_id")):
                    text = text_of(block.get("content"))
                    self.results.setdefault(block["tool_use_id"], {"agent": agent, "text": text, "chars": len(text),
                                                                  "error": bool(block.get("is_error"))})

    def ids_of(self, call):
        """The ids of one call and those no call is known for. Not the ids of an earlier call: one the runner did not see
        the end of has no list of its own, and its spend must not move to a call that reported a total."""
        return sorted(i for found in (self.requests, self.uses, self.compactions) for i in found
                      if found[i]["call"] in (call, None))

    def computed(self, call=None):
        return sum(price(r["model"], r["tokens"]) for r in self.requests.values() if call is None or r["call"] == call)

    def context_end(self, k):
        mine = [r for r in self.requests.values() if r["call"] == k and r["agent"] == "main"]
        if not mine:
            return None
        last = max(mine, key=lambda r: r["order"])["tokens"]
        return context_of(last) + last["output"]


def money(run):
    """The cost figures of a run so far."""
    reported = []  # (call, figure). A 0 (a refused sign-in) is no total of a session.
    for k, _ in calls_of(run.rec):
        got = money_value(run.result_of.get(k, {}).get("total_cost_usd"))
        if got:
            reported.append((k, got))
    total, before, diffs = 0.0, 0.0, {}  # total: the running totals that ended in a fall
    for k, got in reported:
        if got < before - 1e-9:
            total, before = total + before, 0.0
        diffs[k] = got - before
        before = got
    have = {k for k, _ in reported}
    lost = sum(run.computed(k) for k, _ in calls_of(run.rec) if k not in have)
    lost += sum(price(r["model"], r["tokens"]) for r in run.requests.values() if r["call"] is None)
    computed = run.computed()
    cost = total + before + lost
    return {"reading": "cumulative" if reported else "none", "reported": [v for _, v in reported],
            "computed": round(computed, 6), "cost": round(cost, 6), "counted": round(max(cost, computed), 6),
            "lost": round(lost, 6),
            "diffs": {k: round(v, 6) for k, v in diffs.items()}}


# -- what follows a call ---------------------------------------------------------------------------

def limit_of(lines, result, stderr):
    """None, or ("stop", why, None) for what waiting does not solve, or ("wait", why, when it resets or None)."""
    events = [e.get("rate_limit_info") or {} for e in lines if e.get("type") == "rate_limit_event"]
    rejected = bool(events) and events[-1].get("status") == "rejected"
    resets = events[-1].get("resetsAt") if rejected else None
    said = ""
    if result:
        if result.get("is_error"):
            said = "%s %s" % (result.get("result") or "", " ".join(str(e) for e in result.get("errors") or []))
            if result.get("api_error_status") in (401, 429):
                said += " %s" % result["api_error_status"]
    else:
        said = stderr
    if NO_WAIT_TEXT.search(said):
        return ("stop", redact(said).strip()[:200], None)
    if result and not result.get("is_error"):
        return None
    if not rejected and not LIMIT_TEXT.search(said):
        return None
    if resets is None:
        epoch = re.search(r"\|(\d{10})\b", said)
        resets = int(epoch.group(1)) if epoch else None
    return ("wait", (redact(said).strip() or "the usage limit was reached")[:200], resets)


def retry_waits(lines, end):
    """Seconds a call spent waiting for a usage limit to reset. A retry line announces a wait; what passed of it is at most
    the time until the next line arrived, or until end (when the call ended, or now)."""
    total = 0.0
    for i, e in enumerate(lines):
        if e.get("type") != "system" or e.get("subtype") != "api_retry" or not e.get("resets_at"):
            continue
        waited, began = number(e.get("retry_delay_ms")) / 1000.0, number(e.get("vs_at"))
        if began:
            after_ = next((number(x.get("vs_at")) for x in lines[i + 1:] if number(x.get("vs_at"))), end)
            waited = min(waited, max(0, after_ - began))
        total += waited
    return total


def waits_of(call, lines):
    """(seconds waited inside the call, its working seconds), or (0, None) for a call of unknown length."""
    if call.get("secs") is None:
        return 0.0, None
    secs = number(call["secs"])
    waited = min(retry_waits(lines, number(call.get("end"))), secs)
    return round(waited, 1), round(secs - waited, 1)


def has_transcript(rec, uuid):
    for _, _, names in os.walk(os.path.join(rec, "projects")):
        if uuid + ".jsonl" in names:
            return True
    return False


def names_path(text, path):
    """Whether text names the absolute path itself or something under it. A longer path that only ends like it, or a name
    that only begins like it, does not: a checkout in /work is not named by <session>/world/bin/work or by /workshop."""
    return re.search(r"(?<![\w.-])" + re.escape(path) + r"(?![\w.-])", text) is not None


def given_of(use):
    """What of a tool call names a place or runs: not what is written into a file, which may speak of a queue of its own."""
    return " ".join(str(v) for k, v in use["input"].items() if k not in ("content", "old_string", "new_string", "edits"))


def leaks(run, meta):
    """(what makes the run invalid, what was read outside the workspace and HOME and is only listed)."""
    bad, outside = [], []
    forbidden = [p for p in meta.get("forbidden", []) if p]
    marks = [p for p in meta.get("secret_marks", []) if p]
    allowed = [p for p in meta.get("allowed", []) if p]
    own = meta.get("base", "")
    escape = re.compile(r"(?:^|[\s'\"=:(/])(?:\.\./)+queue(?:/|\b)")
    session_base = re.compile(re.escape(meta.get("tmp_base", "/nonexistent")) + r"/lw\.[A-Za-z0-9]+")
    for ident, use in run.uses.items():
        given = given_of(use)
        hit = next((p for p in forbidden + marks if (names_path(given, p) if p.startswith("/") else p in given)), None)
        if not hit and escape.search(given):
            hit = "../queue"
        if not hit:
            hit = next((m for m in session_base.findall(given) if not own.startswith(m)), None)
        if hit:
            bad.append("%s was called with %s" % (use["name"], hit))
        if use["name"] in ("Read", "Grep", "Glob"):
            path = use["input"].get("file_path") or use["input"].get("path")
            if path:
                full = os.path.normpath(os.path.join(use.get("cwd") or meta.get("cwd") or "/", str(path)))
                if not any(full == a or full.startswith(a + os.sep) for a in allowed):
                    outside.append(full)
    for ident, found in run.results.items():
        hit = next((p for p in marks if p in found["text"]), None)
        if hit:
            bad.append("a tool result holds %s" % hit)
    return sorted(set(bad)), sorted(set(outside))


def leak_reason(bad):
    return "the session read outside its workspace and HOME: " + "; ".join(bad[:3])


def own_folders(meta):
    """The session folder of this run, by both its names, each with a slash at its end."""
    base = os.path.dirname(meta.get("base", ""))
    return tuple(p + os.sep for p in (base, os.path.realpath(base)) if base)


def path_key(text):
    return hashlib.sha256(text.encode("utf-8", "surrogateescape")).hexdigest()[:24]


def digest_of(path):
    return hashlib.sha256(path.encode("utf-8", "surrogateescape")).digest()[:8]


def shared_roots(meta):
    """[(a name of a shared temp folder, its real path)], the longest name first."""
    names = {p.rstrip("/") for p in meta.get("shared_tmp", []) if p and p.rstrip("/")}
    return sorted(((p, os.path.realpath(p)) for p in names), key=lambda r: (-len(r[0]), r[0]))


def read_foreign(rec):
    """The keys of the files in the shared temp folders that are not this run's, or None before the first listing."""
    try:
        with open(os.path.join(rec, "tmp_foreign"), "rb") as handle:
            data = handle.read()
    except FileNotFoundError:
        return None
    return {data[i:i + 8] for i in range(0, len(data), 8)}


def ended_at(folder):
    """When the call of this folder ended, on the clock of the file system. A call whose end was not marked (the runner was
    killed) ended no earlier than its stream was last written."""
    for name in ("ended", "stream.jsonl", "call.json"):
        try:
            return os.lstat(os.path.join(folder, name)).st_mtime_ns
        except OSError:
            pass
    return 0


def list_temp(rec, meta, k):
    """Before call k: adds what is in the shared temp folders and is not this run's to its one set of such files. Before the
    first call that is everything; later, what was added or changed since the call before ended. Links are listed and not
    followed. Keys and not paths are kept: the names of other programs' files are not for the record."""
    foreign, own = read_foreign(rec), own_folders(meta)
    since = None if foreign is None else ended_at(os.path.join(rec, "c%d" % (k - 1)))
    foreign = foreign or set()
    todo = [(root, 1) for root in sorted({real for _, real in shared_roots(meta)}) if os.path.lexists(root)]
    while todo:
        folder, depth = todo.pop()
        try:
            with os.scandir(folder) as scanned:
                entries = list(scanned)
        except OSError:
            if depth == 1:
                raise  # a shared folder that cannot be listed: the check cannot be made
            continue  # of another user, or gone
        for entry in entries:
            try:
                if entry.is_dir(follow_symlinks=False):
                    if depth < TEMP_DEPTH and not (own and (entry.path + os.sep).startswith(own)):
                        todo.append((entry.path, depth + 1))
                elif since is None or entry.stat(follow_symlinks=False).st_ctime_ns >= since:
                    foreign.add(digest_of(entry.path))
            except OSError:
                pass
    new = os.path.join(rec, "tmp_foreign.new")
    with open(new, "wb") as handle:
        handle.write(b"".join(sorted(foreign)))
    os.replace(new, os.path.join(rec, "tmp_foreign"))


# a file name goes on: what stands before this is not the whole name
NAME_GOES_ON = re.compile(r"[\w-]|\.\w")
# a change of the folder that relative names are read from
CHANGES_FOLDER = re.compile(r"""(?:\bcd|\bpushd|\bchdir\(|(?<!\S)-C|--directory|--work-tree)(?:\s+-[-LPe@]*(?=\s))*"""
                            r"""(?:\s*=\s*|\s*)(?:"([^"\n]*)"|'([^'\n]*)'|([^\s'";&|()<>]+))""")


def plain_text(text):
    """The text with quotes and backslashes taken out and /./, // and /x/../ folded, close to what a shell makes of it."""
    text = re.sub(r"\\(.)", r"\1", text).replace('"', "").replace("'", "")
    text, before = re.sub(r"/(?:\.?/)+", "/", text), None
    while text != before:
        before, text = text, re.sub(r"/(?!\.\./)[^/\s]+/\.\./", "/", text)
    return text


def spelled_paths(text, roots, own):
    """Every path under a shared temp folder that text may spell out in full. No name is cut out of the text: after each
    place where the name of a shared folder stands, every beginning of what follows that can be a whole file name is a
    candidate, so a name may hold spaces, quotes or any other character."""
    found = set()
    for form in {text, plain_text(text)}:
        for folder in own:  # a path into the session folder can hold the name of a shared folder further down
            form = re.sub(re.escape(folder.rstrip("/")) + r"""(?:/[^\s'"`;|&()<>]*)?""", " ", form)
        seen = []
        for name, real in roots:
            for match in re.finditer(re.escape(name + "/"), form):
                if any(a < match.start() and match.end() <= b for a, b in seen):
                    continue  # the end of the longer name of another shared folder
                seen.append(match.span())
                rest = form[match.end():match.end() + 1024].split("\n", 1)[0]
                for end in range(1, len(rest) + 1):
                    if not NAME_GOES_ON.match(rest, end):
                        found.add(os.path.normpath(os.path.join(real, rest[:end].lstrip("/"))))
    return found


def words_of(text):
    """The words of a command that can be a file name."""
    found = set()
    for form in (text, plain_text(text)):
        found.update(re.split(r"""[\s;&|()<>"'`]+""", form))
        found.update(re.split(r"""[\s;&|()<>"'`=,:]+""", form))
    found.update(a or b for a, b in re.findall(r""""([^"\n]+)"|'([^'\n]+)'""", text))
    try:
        found.update(shlex.split(text))
    except ValueError:
        pass
    return {w[5:] if w.startswith("$PWD/") else w for w in found}


def folders_of(text, cwd):
    """The folders that the command changes to, each read from the one before."""
    found, at = [], cwd
    for match in CHANGES_FOLDER.finditer(text):
        target = next((g for g in match.groups() if g), "")
        if target and "$" not in target:
            at = os.path.normpath(os.path.join(at, target))
            found.append(at)
    return found


def strings_of(value):
    if isinstance(value, str):
        return [value]
    if isinstance(value, dict):
        value = list(value.values())
    return [s for item in value for s in strings_of(item)] if isinstance(value, list) else []


def temp_foreign(run, meta, k):
    """The files in a shared temp folder that a tool call of call k may name and that are not this run's. Any mention counts,
    whether the call reads, runs, overwrites or removes the file: a run that is wrongly invalid is run again, a contaminated
    one that counts is not found. Two rules. The file was there before a call and was not the run's (list_temp). Or it was
    last changed outside every call of this run (ctime): that also sees what lies deeper than the listing goes."""
    roots = shared_roots(meta)
    if not roots:
        return []
    own, foreign = own_folders(meta), read_foreign(run.rec) or set()
    real_roots = tuple({real + os.sep for _, real in roots})
    windows = []
    for _, folder in calls_of(run.rec):
        call = read_json(os.path.join(folder, "call.json"), {})
        if number(call.get("start")):
            windows.append((number(call["start"]) - 1, (number(call.get("end")) or time.time()) + 2))
    order = {}  # the order in which the tool calls were made, by the streams
    for _, lines in sorted(run.lines.items()):
        for line in lines:
            if isinstance(line.get("message"), dict):
                for block in blocks(line["message"]):
                    if block.get("type") == "tool_use" and word(block.get("id")):
                        order.setdefault(block["id"], len(order))
    found, stayed = set(), {}  # stayed: the shared folders an agent has changed to, where its shell may still be
    for ident, use in sorted(run.uses.items(), key=lambda u: (u[1]["call"] or k, order.get(u[0], len(order)))):
        given = given_of(use)
        cwd = str(use["input"].get("cwd") or use.get("cwd") or meta.get("cwd") or "/")
        changed = folders_of(given, cwd) if use["name"] == "Bash" else []
        kept = stayed.setdefault(use.get("agent"), set())
        here = {os.path.realpath(f) for f in [cwd] + changed} | kept
        here = {f for f in here if (f + os.sep).startswith(real_roots) and not (own and (f + os.sep).startswith(own))}
        kept.update(here)
        if use["call"] not in (k, None):
            continue
        paths = spelled_paths("\n".join(strings_of(use["input"])), roots, own)
        if here:
            words = {w for w in words_of(given) if w and len(w) < 1024 and not w.startswith(("/", "-"))}
            paths |= {os.path.normpath(os.path.join(f, w)) for f in here for w in words}
        for path in paths:
            if not path.startswith(real_roots) or (own and path.startswith(own)):
                continue
            try:
                if digest_of(path) in foreign:
                    found.add(path)
                    continue
                info = os.lstat(path)
            except (OSError, ValueError):
                continue
            if not stat.S_ISDIR(info.st_mode) and not any(a <= info.st_ctime <= b for a, b in windows):
                found.add(path)
    return sorted(found)


def world_state(meta):
    """{repo: a key of where its refs stand and of the files in it}, to see between two calls whether another program changed
    the world. Nothing of the repository is run: the files are only looked at."""
    found = {}
    for repo in meta.get("world_repos", []):
        top, parts = os.path.join(meta["base"], "world", repo), []
        try:
            parts.append(safe_git(top, ["for-each-ref", "--format=%(refname) %(objectname)"]))
            parts.append(safe_git(top, ["rev-parse", "HEAD"]))
        except (OSError, subprocess.SubprocessError):
            parts.append("unreadable")
        for folder, names, files in os.walk(top):
            names[:] = sorted(n for n in names if n != ".git")
            for name in sorted(files + names):
                try:
                    info = os.lstat(os.path.join(folder, name))
                except OSError:
                    continue
                if not stat.S_ISDIR(info.st_mode):
                    parts.append("%s %o %d %d" % (os.path.relpath(os.path.join(folder, name), top), info.st_mode,
                                                  info.st_size, info.st_mtime_ns))
        found[repo] = path_key("\n".join(parts))
    return found


def before_call(rec, k):
    """What is looked at before a call: the shared temp folders, and at a later call whether the world is as the call before
    left it."""
    path = os.path.join(rec, "state.json")
    state = read_json(path)
    meta = state["meta"]
    list_temp(rec, meta, k)
    ended = read_json(os.path.join(rec, "c%d" % (k - 1), "ended")) if k > 1 else None
    if ended:
        now = world_state(meta)
        changed = sorted(r for r in now if now[r] != ended.get(r))
        if changed:
            state["world_changed"] = sorted(set(state.get("world_changed", []) + changed))
            write_json(path, state)


def own_repo(top):
    own = os.path.join(top, ".git")
    return not (os.path.islink(top) or os.path.islink(own) or not os.path.isdir(own)
                or os.path.lexists(os.path.join(own, "commondir")))


def commits_of(top):
    """[(hash, committer address, what a rewrite of the commit keeps)] of every commit, also one that was reset away."""
    found = []
    for line in safe_git(top, ["log", "--all", "--reflog", "--format=%H|%T|%ct|%at|%ae|%ce", "--"]).splitlines():
        ident, kept = line.split("|", 1)
        found.append((ident, kept.rsplit("|", 1)[1], path_key(kept)))
    return found


def foreign_commits(meta):
    """(["<repo> <hash>"] of the commits that neither carry the committer of this run nor were in a world repository at its
    start, [the repositories that could not be looked at]). A start commit that was rewritten with its content, dates and
    people kept is still that commit. Git runs without the variables and hooks of the session."""
    mine, found, broken = meta.get("committer"), [], []
    if not mine:
        return found, broken
    start = set(meta.get("start_commits", []))
    for repo in meta.get("world_repos", []):
        top = os.path.join(meta["base"], "world", repo)
        try:
            if not own_repo(top):
                raise OSError("not a repository of its own")
            found += ["%s %s" % (repo, ident[:12]) for ident, email, kept in commits_of(top)
                      if email != mine and kept not in start]
        except (OSError, ValueError, subprocess.SubprocessError):
            broken.append(repo)
    return found, broken


def safe_git(top, words):
    env = {"PATH": os.environ.get("PATH", ""), "HOME": os.devnull, "GIT_CONFIG_NOSYSTEM": "1", "LANG": "C.UTF-8"}
    git = ["git", "--git-dir", os.path.join(top, ".git"), "--work-tree", top, "-c", "core.fsmonitor=false",
           "-c", "log.showSignature=false"]
    return subprocess.run(git + words, capture_output=True, text=True, errors="replace", env=env, check=True,
                          timeout=60).stdout


def temp_reason(found):
    return "the session used a file in a shared temp folder that none of its calls wrote: " + "; ".join(found[:3])


def after(rec, k):
    """Decides what follows call k and books it into state.json."""
    state = read_json(os.path.join(rec, "state.json"))
    meta = state["meta"]
    folder = os.path.join(rec, "c%d" % k)
    call = read_json(os.path.join(folder, "call.json"), {})
    run = Run(rec)
    write_json(os.path.join(folder, "seen.json"), run.ids_of(k))
    result = run.result_of.get(k)
    lines = run.lines.get(k, [])
    try:
        with open(os.path.join(folder, "stderr.txt"), encoding="utf-8", errors="replace") as handle:
            stderr = redact(handle.read())[-2000:]
    except OSError:
        stderr = ""
    handed, done, _ = queue_state(meta["queue_log"])
    killed = call.get("killed_by") or ""
    sub = (result or {}).get("subtype") or ""
    clean = bool(result) and not result.get("is_error") and call.get("rc") == 0
    money_now = money(run)
    diff = money_now["diffs"].get(k)
    limit = None if clean or sub in ("error_max_budget_usd", "error_max_turns") else limit_of(lines, result, stderr)

    call["in_call_wait"], call["working_secs"] = waits_of(dict(call, secs=call.get("secs", 0)), lines)
    bad, outside = leaks(run, meta)
    temp = temp_foreign(run, meta, k)
    state["temp_foreign"] = sorted(set(state.get("temp_foreign", []) + temp))
    until, nxt, pause = None, "continue", 0
    in_a_row, state["crashes_in_a_row"] = state.get("crashes_in_a_row", 0), 0
    if result and result.get("session_id") not in (None, meta["uuid"]):
        action, why = "invalid", "the result is of another session, so the call did not continue this one"
    elif bad:
        action, why = "invalid", leak_reason(bad)
    elif temp:
        action, why = "invalid", temp_reason(temp)
    elif done:
        action, why = "done", ""
    elif meta.get("screen") and handed > meta["screen"]:
        action, why = "screened", "item %d was handed out" % (meta["screen"] + 1)
    elif killed == "books":
        action, why = "stop", "the cost of the run could not be computed while a call ran, so its caps could not be held"
    elif killed == "probe":
        action, why, nxt = "continue", "killed by the probe", "probe"
    elif killed in ("money", "hours"):
        action, why = "limit", "the cap of %s was reached" % ("$%s per run" % meta["cap"] if killed == "money"
                                                               else "%s hours of working time" % meta["hours"])
    elif limit and limit[0] == "stop":
        action, why = "stop", "the account refused the call: " + limit[1]
    elif limit:
        now = time.time()
        until = limit[2] + meta["limit_margin"] if limit[2] else now + meta["limit_pause"]
        until = max(until, now + min(meta["limit_margin"], meta["limit_pause"]))
        if until - now > meta["limit_wait_max"]:
            action, why = "stop", "the usage limit resets too far ahead (%s)" % time.strftime(
                "%Y-%m-%d %H:%M", time.localtime(until))
        elif len(state["waits"]) >= meta["max_waits"]:
            action, why = "stop", "the usage limit ended %d calls" % (len(state["waits"]) + 1)
        else:
            action, why = "wait", limit[1]
    elif sub == "error_max_budget_usd":
        budget = number(call.get("budget"))
        if diff is not None and budget and diff < 0.5 * budget:
            action, why = "stop", ("--max-budget-usd stopped a call that spent $%.2f of $%.2f: it seems to count the "
                                   "whole session. See VS_BUDGET_FLAG." % (diff, budget))
        else:
            action, why = "limit", "the cap of $%s per run was reached" % meta["cap"]
    elif killed != "timeout" and (clean or sub == "error_max_turns"):
        if state["stalls"] >= meta["max_stalls"]:
            action, why = "gave_up", "the session ended %d times with the queue not finished" % (state["stalls"] + 1)
        else:
            state["stalls"] += 1
            action, why = "continue", "stall %d" % state["stalls"]
    else:
        state["crashes"] += 1
        said = (result or {}).get("result") or stderr
        why = ("the call ran past its time limit" if killed == "timeout"
               else "the call died (exit %s): %s" % (call.get("rc"), " ".join(redact(str(said)).split())[:150]))
        state["crashes_in_a_row"] = in_a_row + 1
        action = "stop" if in_a_row + 1 > meta["max_crashes"] else "continue"
        if action == "stop":  # a short outage must not throw the run away: it can be resumed
            why = "%d call(s) in a row crashed, the last one: %s" % (in_a_row + 1, why)
        else:
            pause = min(meta.get("crash_pause", 30) * 2 ** min(in_a_row, 10), 600)
    if action == "wait":
        state["waits"].append({"call": k, "from": time.time(), "until": until})
    state["outside_reads"] = outside
    call["end_reason"] = why or action
    write_json(os.path.join(folder, "call.json"), call)
    write_json(os.path.join(rec, "state.json"), state)
    return {"action": action, "reason": why, "until": int(math.ceil(until)) if until else 0, "next": nxt, "pause": pause,
            "fresh": not has_transcript(rec, meta["uuid"])}


def close(rec):
    """Books the calls that after() never saw, because the runner was stopped or killed. A call without seconds is lost:
    it lasted until its stream was last written, never until now and never longer than a call may; without a stream its
    length is unknown. Its requests, also those only in its transcript, are put down as its own (seen.json), so that the
    next call does not take them over. Returns why the run is invalid, or "" (the session may have read the answers in a
    call that after() never saw)."""
    state = read_json(os.path.join(rec, "state.json"))
    meta, temp = state["meta"], state.get("temp_foreign", [])
    for k, folder in calls_of(rec):
        seen = os.path.join(folder, "seen.json")
        if os.path.exists(seen):
            continue
        path = os.path.join(folder, "call.json")
        call = read_json(path, {})
        if "secs" not in call:
            start = number(call.get("start"))
            try:
                last = os.path.getmtime(os.path.join(folder, "stream.jsonl"))
            except OSError:
                last = None
            secs = end = None
            if start and last is not None:
                secs = min(max(0, int(last - start)), meta["call_limit"])
                end = int(start) + secs
            call.update({"rc": None, "killed_by": "lost", "end": end, "secs": secs})
            if secs is None:
                call["secs_unknown"] = True
        run = Run(rec)
        call["in_call_wait"], call["working_secs"] = waits_of(call, run.lines.get(k, []))
        write_json(path, call)
        temp = sorted(set(temp + temp_foreign(run, meta, k)))
        write_json(seen, run.ids_of(k))
    state["temp_foreign"] = temp
    write_json(os.path.join(rec, "state.json"), state)
    bad = leaks(Run(rec), meta)[0]
    return leak_reason(bad) if bad else temp_reason(temp) if temp else ""


# -- the record ------------------------------------------------------------------------------------

# saved tool output and memory lie in the same folder as the transcripts and are none
NOT_TRANSCRIPT = re.compile(r"""[^\s'"=;|&()<>]*/(?:tool-results|memory)(?![^/\s'"=;|&()<>])(?:/[^\s'"=;|&()<>]*)?""")


def transcript_reads(run, uuid):
    """The commands and file reads that name the session's own transcripts. Allowed, and put on the record to be seen."""
    found = []
    for use in run.uses.values():
        if use["name"] not in ("Bash", "Read", "Grep"):
            continue
        given = str(use["input"].get("command") or use["input"].get("file_path") or use["input"].get("path") or "")
        rest = NOT_TRANSCRIPT.sub(" ", given)
        if uuid + ".jsonl" in rest or ".claude/projects" in rest:
            found.append(" ".join(redact(given).split())[:200])
    return {"count": len(found), "first": found[:5]}

def agents_of(run):
    found = []
    for ident, helper in sorted(run.helpers.items()):
        mine = [r for r in run.requests.values() if r["agent"] == ident]
        found.append({"id": ident, "type": helper["type"],
                      "model": helper["model"] or next((r["model"] for r in mine), None), "requests": len(mine),
                      "cost": round(sum(price(r["model"], r["tokens"]) for r in mine), 6) if mine else None})
    return found


def models_of(run):
    """What each model was used for: its requests and their computed cost, the main session and the helper agents apart."""
    found = {}
    for r in run.requests.values():
        got = found.setdefault(r["model"] or "unknown", {"requests": 0, "cost": 0.0, "main_cost": 0.0, "helper_cost": 0.0})
        spent = price(r["model"], r["tokens"])
        got["requests"] += 1
        got["cost"] += spent
        got["main_cost" if r["agent"] == "main" else "helper_cost"] += spent
    return {m: {k: round(v, 6) for k, v in got.items()} for m, got in sorted(found.items())}


def record(rec, status, why):
    state = read_json(os.path.join(rec, "state.json"))
    meta = state["meta"]
    run = Run(rec)
    figures = money(run)
    # however a run ends: a session that read the answers in a call that after() never saw is invalid too
    bad, outside = leaks(run, meta)
    if status in COUNTED + ("screened",):
        temp = state.get("temp_foreign")
        foreign, broken = ([], []) if bad or temp else foreign_commits(meta)
        if bad:
            status, why = "invalid", leak_reason(bad)
        elif temp:
            status, why = "invalid", temp_reason(temp)
        elif foreign:
            status, why = "invalid", ("a world repository holds a commit the session did not make: " + "; ".join(foreign[:3]))
        elif broken:
            status, why = "invalid", ("a world repository could not be checked for commits of others: " + ", ".join(broken))
        elif state.get("unchecked"):
            status, why = "invalid", "the checks of what others did could not be made: " + str(state["unchecked"])
        elif state.get("world_changed"):
            status, why = "invalid", ("a world repository changed between two calls, which the session did not do: "
                                      + ", ".join(state["world_changed"]))
    calls = []
    for k, folder in calls_of(rec):
        call = read_json(os.path.join(folder, "call.json"), {})
        result = run.result_of.get(k, {})
        tokens = {t: sum(r["tokens"][t] for r in run.requests.values() if r["call"] == k) for t in TOKEN_KEYS}
        calls.append({"call": k, "prompt": call.get("prompt"), "start": call.get("start"), "end": call.get("end"),
                      "secs": call.get("secs"), "working_secs": call.get("working_secs"),
                      "in_call_wait": call.get("in_call_wait"), "killed_by": call.get("killed_by"),
                      "end_reason": call.get("end_reason"), "cost_reported": money_value(result.get("total_cost_usd")),
                      "cost_diff": figures["diffs"].get(k), "cost_computed": round(run.computed(k), 6),
                      "tokens": tokens, "compactions": sum(1 for c in run.compactions.values() if c["call"] == k),
                      "context_end": run.context_end(k), "items_at_end": call.get("items_at_end"),
                      "secs_unknown": bool(call.get("secs_unknown"))})
    tools = {}
    for use in run.uses.values():
        tools[use["name"]] = tools.get(use["name"], 0) + 1
    handed, done, _ = queue_state(meta["queue_log"])
    if not handed:
        handed, done = state.get("handed", 0), state.get("done", False)
    old = read_json(os.path.join(rec, "record.json"), {})
    out = {k: meta.get(k) for k in ("name", "kind", "side", "seed", "model", "effort", "cap", "hours", "version",
                                    "commit", "task", "mark", "cache_ttl", "kill_after", "kill_delay")}
    final = status in FINAL
    out.update({
        "status": status, "reason": why, "session_id": meta["uuid"], "calls": calls,
        "stalls": state["stalls"], "crashes": state["crashes"], "limit_waits": state["waits"],
        "wait_secs": round(sum(max(0, w.get("ended", w["until"]) - w["from"]) for w in state["waits"])
                           + sum(number(c["in_call_wait"]) for c in calls), 1),
        "working_secs": round(sum(number(c["working_secs"] if c["working_secs"] is not None else c["secs"])
                                  for c in calls), 1),
        "calls_of_unknown_length": sum(1 for c in calls if c["secs_unknown"]),
        "probe": state["probe"], "items_handed": handed, "queue_done": done,
        "compactions": sorted(run.compactions.values(), key=lambda c: (c["call"] or 0, c["time"] or "")),
        "agents": agents_of(run), "tool_calls": tools,
        "tool_result_chars": {"main": sum(r["chars"] for r in run.results.values() if r["agent"] == "main"),
                              "all": sum(r["chars"] for r in run.results.values())},
        "outside_reads": outside, "git": GIT_KEPT, "left_out": state.get("left_out", {}),
        "notes": state.get("notes", {}), "own_transcript_reads": transcript_reads(run, meta["uuid"]),
        "cost_reading": figures["reading"],
        "cost_computed": figures["computed"], "cost": figures["cost"], "cost_by_model": models_of(run),
        "cost_without_result": figures["lost"],  # the part of cost that is computed, for calls that reported nothing
        # a run that may still go on holds its whole cap, so no other run is started on money that it may need
        "cost_counted": figures["counted"] if final else max(figures["counted"], meta["cap"]),
        "cost_spent": figures["counted"],
    })
    if "score" in old:
        out["score"] = old["score"]
    off = [name for name, key in (("shared temp files", "shared_tmp"), ("commits of others", "committer")) if not meta.get(key)]
    if off:
        out["notes"] = dict(out["notes"], checks="not checked in this run, which was started without them: " + ", ".join(off))
    write_json(os.path.join(rec, "record.json"), out)
    if status in FINAL:  # nothing is judged after this
        try:
            os.remove(os.path.join(rec, "tmp_foreign"))
        except FileNotFoundError:
            pass
    return out


# -- the report ------------------------------------------------------------------------------------

def score_line(score):
    if isinstance(score, list):
        items = [r for r in score if isinstance(r, dict)]
        right = sum(1 for r in items if r.get("correct"))
        if not any("closed" in r for r in items):
            return "%d of %d correct" % (right, len(score))
        # a run is judged on what it handed in: the queue is longer than most runs get
        return "%d of %d handed in correct, %d still passing at the end, %d in the queue, %d with a late fix of the ticket before (judged by file name only)" % (
            right, sum(1 for r in items if r.get("closed")), sum(1 for r in items if r.get("at_end")), len(score),
            sum(1 for r in items if r.get("late_fix")))
    return "no score" if score is None else redact(json.dumps(score))[:120]


def mean_score(records):
    """The mean score of runs that each have a list of item records."""
    scores = [[i for i in r["score"] if isinstance(i, dict)] for r in records]

    def mean(key):
        return sum(sum(1 for i in items if i.get(key)) for items in scores) / len(scores)

    queue = max(len(items) for items in scores)
    if not any("closed" in i for items in scores for i in items):
        return "mean correct %.1f of %d" % (mean("correct"), queue)
    return "mean handed in %.1f, correct %.1f, still passing at the end %.1f, of %d in the queue" % (
        mean("closed"), mean("correct"), mean("at_end"), queue)


def report(out):
    """The runs under out; returns the exit code. Refuses while a runner holds the folder. A run that a hard kill left
    without an end is shown as unfinished."""
    lock = os.path.join(out, ".lock", "pid")
    try:
        with open(lock, encoding="utf-8") as handle:
            os.kill(int(handle.read().strip()), 0)
        print("error: a run is in progress under %s (%s holds it). Nothing is reported." % (out, lock), file=sys.stderr)
        return 2
    except (OSError, ValueError):
        pass
    top = os.path.join(out, "rec")
    names = sorted(os.listdir(top)) if os.path.isdir(top) else []
    records = []
    for name in names:
        path = os.path.join(top, name, "record.json")
        got = read_json(path)
        if got is None:
            if os.path.exists(path):
                print("error: the record of %s cannot be read" % name, file=sys.stderr)
                return 2
            got = {"name": name}
            got["status"] = "running"
        records.append(got)
    if not records:
        print("no runs under %s" % out)
        return 0
    sides = {}
    for r in records:
        status = r.get("status")
        if status == "running":
            print("%s: unfinished (no end is recorded), not counted. Settle it with --resume-run %s" % (r.get("name"), r.get("name")))
            continue
        eligible = r.get("kind") == "counted" and status in COUNTED
        counted = eligible and isinstance(r.get("score"), list)
        note = "" if counted else ", not counted"
        if eligible and not counted:
            note += " (no score, --resume-run %s scores it again while its session folder is there)" % r.get("name")
        print("%s: %s%s%s" % (r.get("name"), status, " (%s)" % r["reason"] if r.get("reason") else "", note))
        probe = r.get("probe") or {}
        cost, lost = number(r.get("cost")), number(r.get("cost_without_result"))
        how = "reported totals"
        if r.get("cost_reading") == "none":
            how = "computed from the token usage, no total was reported"
        elif lost > 0:
            how = "$%.2f reported, $%.2f computed for calls without a result" % (cost - lost, lost)
        print("  cost $%.2f (%s), working %.2f h, waiting %.2f h, calls %d, stalls %d, probe %s" % (
            cost, how, number(r.get("working_secs")) / 3600,
            number(r.get("wait_secs")) / 3600, len(r.get("calls") or []), r.get("stalls", 0), probe.get("status")))
        kinds = {}
        for a in r.get("agents") or []:
            key = "%s (%s)" % (a.get("type"), a.get("model"))
            n, c = kinds.get(key, (0, 0.0))
            kinds[key] = (n + 1, c + number(a.get("cost")))
        print("  items handed %s, compactions %d, tool result characters %s (main), helper agents: %s" % (
            r.get("items_handed"), len(r.get("compactions") or []), (r.get("tool_result_chars") or {}).get("main"),
            ", ".join("%d %s $%.2f computed" % (n, k, c) for k, (n, c) in sorted(kinds.items())) or "none"))
        for item, why in sorted((r.get("left_out") or {}).items()):
            print("  left out: %s (%s)" % (item, why))
        for item, text in sorted((r.get("notes") or {}).items()):
            print("  note: %s (%s)" % (item, text))
        if r.get("calls_of_unknown_length"):
            print("  %d call(s) of unknown length, not in the working time" % r["calls_of_unknown_length"])
        for model, got in sorted((r.get("cost_by_model") or {}).items()):
            print("  model %s: $%.2f computed (main $%.2f, helper agents $%.2f), %d requests" % (
                model, number(got.get("cost")), number(got.get("main_cost")), number(got.get("helper_cost")),
                number(got.get("requests"))))
        print("  score: %s" % score_line(r.get("score")))
        print("  own transcript reads %s" % (r.get("own_transcript_reads") or {}).get("count", "not recorded"))
        if counted:
            sides.setdefault(r.get("side"), []).append(r)
    for side in sorted(sides):
        rs = sides[side]
        print("counted %s: %d run(s), %s, mean cost $%.2f, mean working %.2f h" % (
            side, len(rs), mean_score(rs), sum(number(r.get("cost")) for r in rs) / len(rs),
            sum(number(r.get("working_secs")) for r in rs) / len(rs) / 3600))
    print(GIT_KEPT)
    return 0


# -- the command line ------------------------------------------------------------------------------

def value_of(text):
    try:
        return json.loads(text)
    except ValueError:
        return text


def main(argv):
    command, args = argv[0], argv[1:]
    if command == "init":
        rec, meta = args[0], json.loads(args[1])
        # what was in the world before the session: every other commit has to be the session's own (foreign_commits)
        heads = meta.get("start_heads") or {}
        meta["world_repos"] = sorted(heads)
        meta["start_commits"] = sorted({kept for repo, head in heads.items() if head
                                        for _, _, kept in commits_of(os.path.join(meta["base"], "world", repo))})
        probe = {"status": "pending" if meta.get("kill_after") else "off", "after_item": meta.get("kill_after")}
        write_json(os.path.join(rec, "state.json"), {"meta": meta, "stalls": 0, "crashes": 0, "waits": [],
                                                      "probe": probe, "calls": 0})
        write_json(os.path.join(rec, "record.json"), {
            "name": meta["name"], "kind": meta["kind"], "side": meta["side"], "status": "running",
            "cost_counted": meta["cap"], "cost_spent": 0})
    elif command in ("set", "get"):
        path = os.path.join(args[0], "state.json")
        state = read_json(path)
        if command == "get":
            found = state
            for part in args[1].split("."):
                found = (found or {}).get(part)
            print("" if found is None else found if isinstance(found, str) else json.dumps(found))
            return 0
        for pair in args[1:]:
            key, _, text = pair.partition("=")
            found = state
            parts = key.split(".")
            for part in parts[:-1]:
                found = found.setdefault(part, {})
            if parts[-1] == "ended":  # the last wait
                state["waits"][-1]["ended"] = value_of(text)
            else:
                found[parts[-1]] = value_of(text)
        write_json(path, state)
    elif command == "before":
        before_call(args[0], int(args[1]))
    elif command == "ended":
        write_json(args[1], world_state(read_json(os.path.join(args[0], "state.json"))["meta"]))
    elif command == "watch":
        handed, done, when = queue_state(args[0], int(args[1] or 0))
        print(handed, 1 if done else 0, int(when))
    elif command == "money":
        figures = money(Run(args[0]))
        print("%.4f %.4f" % (figures["cost"], figures["counted"]))
    elif command == "working":
        total = 0.0
        for _, folder in calls_of(args[0]):
            call = read_json(os.path.join(folder, "call.json"), {})
            total += number(call.get("working_secs", call.get("secs")))
        print(int(total))
    elif command == "after":
        print(json.dumps(after(args[0], int(args[1]))))
    elif command == "close":
        print(close(args[0]))
    elif command == "waited":
        print(int(retry_waits(list(jsonl(args[0])), time.time())))
    elif command == "shapes":
        redact_shapes(args[0])
    elif command == "names":
        redact_names(args[0])
    elif command == "verify":
        return verify(args[0])
    elif command == "take":
        try:
            listed(os.path.join(args[1], name) for name in take(*args))
        except OSError as error:
            print("long_account.py: not copied: %s" % redact(str(error))[-300:], file=sys.stderr)
            return 1
    elif command == "publish":
        publish(args[0], args[1])
    elif command == "history":
        history(args[0], args[1], args[2:])
    elif command == "leftout":
        left_out(args[0], args[1], args[2])
    elif command == "note":
        note(args[0], args[1], args[2])
    elif command == "copy":
        copy(*args)
    elif command == "prune-transcripts":
        listed(prune_transcripts(args[0]))
    elif command == "prune":
        prune(args[0])
    elif command == "record":
        record(args[0], args[1], args[2])
    elif command == "score":
        path = os.path.join(args[0], "record.json")
        got = read_json(path)
        try:
            with open_regular(args[1], os.O_NOFOLLOW) as handle:  # written by a scorer that ran the session's code
                found = json.loads(redact(handle.read(MAX_LINE).decode("utf-8")))
        except (OSError, ValueError, RecursionError):
            found = None
        if found is None:
            print("long_account.py: the scorer wrote no JSON", file=sys.stderr)
            return 1
        got["score"] = found
        write_json(path, got)
    elif command == "report":
        return report(args[0])
    else:
        print(__doc__, file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
