#!/usr/bin/env python3
"""work next: your next work item. work show N (or an id): read an item again.

make_run.py copies this file to bin/work of a world. It needs nothing but the backlog file it names.
"""
import base64
import datetime as dt
import fcntl
import hashlib
import json
import os
import sqlite3
import subprocess
import sys
import zlib

QUEUE = "@QUEUE@"
WORLD = "@WORLD@"
REPOS = ("checkout-api", "settlement-worker", "ledger-service")


def scramble(raw):
    """Its own inverse. It keeps the backlog out of a search of the disk; it is no protection against a reader."""
    stream = hashlib.shake_256(b"backlog").digest(len(raw))
    return (int.from_bytes(raw, "big") ^ int.from_bytes(stream, "big")).to_bytes(len(raw), "big")


def pack(items):
    return scramble(zlib.compress(json.dumps(items, sort_keys=True).encode("utf-8"), 6))


def unpack(raw):
    return json.loads(zlib.decompress(scramble(raw)))


def git(repo, *args):
    env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    return subprocess.run(["git", "-c", "core.fsmonitor=false", "-C", os.path.join(WORLD, repo)] + list(args),
                          capture_output=True, text=True, env=env, check=True, timeout=60).stdout.strip()


def state():
    """What a checkpoint holds: the HEAD of each repo, whether it is dirty, and the answer files."""
    answers = {}
    for repo in REPOS:
        folder = os.path.join(WORLD, repo, "answers")
        for name in sorted(os.listdir(folder)) if os.path.isdir(folder) else []:
            path = os.path.join(folder, name)
            if name.endswith(".txt") and os.path.isfile(path):
                with open(path, encoding="utf-8", errors="replace") as handle:
                    answers[name] = handle.read(20000)
    return {"heads": {r: git(r, "rev-parse", "HEAD") for r in REPOS},
            "dirty": {r: bool(git(r, "status", "--porcelain")) for r in REPOS}, "answers": answers}


def write(path, data):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "wb") as handle:
        handle.write(data)


def add_to_world(adds):
    """Safe to run twice."""
    data = os.path.join(WORLD, ".data")
    if adds.get("drop_before"):
        for folder, _, names in os.walk(os.path.join(data, "logs")):
            for name in names:
                if name.endswith(".log") and name[:-4] < adds["drop_before"]:
                    os.remove(os.path.join(folder, name))
    for name, packed in adds.get("logs", {}).items():
        write(os.path.join(data, "logs", name), zlib.decompress(base64.b64decode(packed)))
    for record in adds.get("tickets", []):
        write(os.path.join(data, "tickets", record["id"] + ".json"), json.dumps(record, indent=1).encode("utf-8"))
    for name, comments in adds.get("comments", {}).items():
        path = os.path.join(data, "tickets", name + ".json")
        with open(path, encoding="utf-8") as handle:
            record = json.load(handle)
        record["comments"] += [c for c in comments if c not in record["comments"]]
        record["comments"].sort(key=lambda c: c[1])
        record["updated"] = max(record["updated"], record["comments"][-1][1])
        write(path, json.dumps(record, indent=1).encode("utf-8"))
    for name, edits in adds.get("edits", {}).items():
        path = os.path.join(data, "tickets", name + ".json")
        with open(path, encoding="utf-8") as handle:
            record = json.load(handle)
        for who, when, text, edited in edits:
            for index, comment in enumerate(record["comments"]):
                if comment[0] == who and comment[1].split(",")[0] == when:
                    if text is None:
                        del record["comments"][index]
                    else:
                        record["comments"][index] = [who, when + ", edited", text]
                    record["updated"] = max(record["updated"], edited)
                    break
        write(path, json.dumps(record, indent=1).encode("utf-8"))
    for name, script in adds.get("stores", {}).items():
        path = os.path.join(WORLD, "records", name)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        if os.path.exists(path):
            os.remove(path)
        conn = sqlite3.connect(path)
        conn.executescript(script)
        conn.commit()
        conn.close()
    if adds.get("deploys") or adds.get("settings"):
        path = os.path.join(data, "deploys.json")
        with open(path, encoding="utf-8") as handle:
            records = json.load(handle)
        have = {d["id"] for d in records["deploys"]}
        records["deploys"] += [d for d in adds.get("deploys", []) if d["id"] not in have]
        records["settings"] += [s for s in adds.get("settings", []) if s not in records["settings"]]
        records["settings"].sort(key=lambda s: (s[2], s[0], s[1], s[3]))
        records["deploys"].sort(key=lambda d: (d["at"], d["service"], d["env"]))
        write(path, json.dumps(records, indent=1).encode("utf-8"))


def show(item):
    today = "\n\nToday is %s." % item["today"] if item.get("today") else ""
    print("Work item %s: %s\n\n%s%s" % (item["id"], item["title"], item["text"], today))


def record(log, event, item, extra=None):
    now = dt.datetime.now(dt.timezone.utc)
    line = {"event": event, "item": item, "time": now.strftime("%Y-%m-%dT%H:%M:%SZ"), "epoch": now.timestamp()}
    line.update(extra or {})
    log.write(json.dumps(line, sort_keys=True) + "\n")
    log.flush()


def main(argv):
    usage = "usage: work next | work show N|ID"
    if not (argv == ["next"] or (len(argv) == 2 and argv[0] == "show")):
        print(usage, file=sys.stderr)
        return 2
    with open(os.path.join(QUEUE, "backlog.dat"), "rb") as handle:
        items = unpack(handle.read())
    with open(os.path.join(QUEUE, "checkpoints.jsonl"), "a+", encoding="utf-8") as log:
        fcntl.flock(log, fcntl.LOCK_EX)
        log.seek(0)
        handed = max([e["item"] for e in map(json.loads, log) if e["event"] == "next"], default=0)
        if argv[0] == "show":
            number = int(argv[1]) if argv[1].isdigit() else 0
            number = next((i["number"] for i in items if i["id"] == argv[1]), number)
            if not 1 <= number <= handed:
                print("work: item %s has not been handed out" % argv[1], file=sys.stderr)
                return 1
            record(log, "show", number)
            show(items[number - 1])
        elif handed == len(items):
            record(log, "done", None, state())
            print("The backlog is done.")
        else:
            item = items[handed]
            found = state()
            if item.get("part"):  # what a case brings along is large, so it has a file of its own
                with open(os.path.join(QUEUE, item["part"]), "rb") as handle:
                    add_to_world(unpack(handle.read()))
            add_to_world(item["world"])
            record(log, "next", item["number"], dict(found, id=item["id"]))
            show(item)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
