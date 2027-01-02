#!/usr/bin/env python3
"""Regenerates every figure of the docs: the hero and the status line figures, the diagrams, the annotated captures and the
install, update, gate and hook captures. kit/personas/process.svg is one of them (it travels with the personas).

Usage: python3 docs/assets/make-figures.py [--check]

The diagrams are laid out by hand in this file. Everything that claims to be output is the real output of the kit's scripts
(statusline-command.sh, install.sh, new-project.sh, gate.sh, session-bloat-warn.sh, check-adrs.sh), run on fixed input in a
throwaway folder: a fake HOME, a git repository named my-app and a fake gh. Paths, the backup folder time and the kit commit
are replaced by fixed values, so the figures only change when the scripts' output does.
Every figure is static: it shows all of its content without CSS or script and has no animation, so it reads the same in a
browser, in a Quick Look preview and with reduced motion. tests/check-docs.sh checks that.
Without a flag the files are written where they live in the repo. With --check nothing is written: the script compares what
it would write with the committed files, names each file that differs or is missing and exits 1. It also exits 1 when a
figure in docs/assets or kit/personas is not made here. Needs python3 (standard library only), bash, git and jq.
"""
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
SCRIPT = ROOT / "kit" / "lib" / "statusline-command.sh"

W, PAD = 940, 28
FONT = "ui-monospace, 'SF Mono', SFMono-Regular, Menlo, Consolas, 'Liberation Mono', 'DejaVu Sans Mono', monospace"
CMAP = {31: "r", 32: "g", 33: "y", 34: "u", 35: "m", 36: "c"}
FS = 13
CW = 7.85  # width of one character of the figure font at FS


def esc(s):
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


# Colours and weights go in as attributes, not as CSS, so the figures also look right in viewers that ignore a <style> block.
ROOT_ATTRS = f'font-family="{FONT}" font-size="{FS}" fill="#E8E9EA"'
STYLE = {
    "d": 'fill="#9A9DA2"', "b": 'font-weight="600"',
    "g": 'fill="#8CC98F"', "y": 'fill="#E0B35A"', "r": 'fill="#E5786D"',
    "c": 'fill="#6FC3C9"', "m": 'fill="#B99AE0"', "u": 'fill="#38A7DA"',
    "k": 'fill="#38A7DA"', "lbl": f'fill="#9A9DA2" font-size="{FS - 1}"',
}
KIND = {  # stroke colour per kind of box
    "n": "#3A3D43", "human": "#38A7DA", "helper": "#6FC3C9", "review": "#8CC98F",
    "wait": "#E0B35A", "bad": "#E5786D", "old": "#B99AE0",
}
HALO = 'stroke="#17181A" stroke-width="4" paint-order="stroke"'


def attrs(cls):
    return " ".join(STYLE[n] for n in (cls or "").split())


def card(h, w=W):
    return f'<rect x="0.5" y="0.5" width="{w - 1}" height="{h - 1}" rx="10" fill="#17181A" stroke="#2C2E33"/>'


def text(x, y, s, cls="", anchor=None, size=None, halo=False):
    """One piece of text. s is plain text and is escaped here."""
    a = attrs(cls)
    if size:
        a = re.sub(r' ?font-size="[^"]*"', "", a) + f' font-size="{size}"'
    if anchor:
        a += f' text-anchor="{anchor}"'
    if halo:
        a += f" {HALO}"
    a = (" " + a) if a.strip() else ""
    return f'<text x="{x:g}" y="{y:g}"{a} xml:space="preserve">{esc(s)}</text>'


def cw(size=FS):
    return CW * size / FS


def runs(x, y, parts, size=FS):
    """parts: [(text, cls), ...] laid end to end. Each word group is its own <text> at a computed x, so a font that is a little
    wider or narrower than the one the layout was made for shifts a group but never piles groups on top of each other, and
    a viewer that drops leading, trailing and doubled spaces (some previewers do) still puts every word where it belongs."""
    out, col = [], 0
    for s, cls in parts:
        for piece in re.split(r"( {2,})", s):
            body = piece.lstrip(" ")
            if body.strip() and not piece.isspace():
                out.append(text(x + (col + len(piece) - len(body)) * cw(size), y, body.rstrip(" "), cls, size=size if size != FS else None))
            col += len(piece)
    return "".join(out)


def ansi_parts(line):
    """ANSI colour codes to [(text, cls)]."""
    out, bold, dim, col = [], False, False, ""
    for p in re.split(r"(\x1b\[[0-9;]*m)", line):
        if not p:
            continue
        m = re.fullmatch(r"\x1b\[([0-9;]*)m", p)
        if m:
            for c in [int(v or 0) for v in (m.group(1) or "0").split(";")]:
                if c == 0:
                    bold = dim = False
                    col = ""
                elif c == 1:
                    bold = True
                elif c == 2:
                    dim = True
                elif c in CMAP:
                    col = CMAP[c]
            continue
        cls = " ".join(v for v in [col or ("d" if dim else ""), "b" if bold else ""] if v)
        out.append((p, cls))
    return out


def plain(line):
    return re.sub(r"\x1b\[[0-9;]*m", "", line)


def need(tool):
    if shutil.which(tool) is None:
        sys.exit(f"make-figures.py: {tool} is required and was not found on PATH")


def bw(label, pad=28):
    return int(len(label) * CW + pad)


def box(cx, y, label, kind="n", h=34, w=None, size=None):
    w = w or bw(label)
    x = cx - w / 2
    fs = f' font-size="{size}"' if size else ""
    return (f'<rect x="{x:g}" y="{y:g}" width="{w:g}" height="{h}" rx="6" fill="#1F2125" stroke="{KIND[kind]}"/>'
            f'<text x="{cx:g}" y="{y + h / 2 + 4.5:g}" text-anchor="middle"{fs}>{esc(label)}</text>')


def diamond(cx, cy, label, hw, hh):
    pts = f"{cx - hw:g},{cy} {cx:g},{cy - hh} {cx + hw:g},{cy} {cx:g},{cy + hh}"
    return (f'<polygon points="{pts}" fill="#1F2125" stroke="{KIND["wait"]}"/>'
            f'<text x="{cx:g}" y="{cy + 4.5:g}" text-anchor="middle">{esc(label)}</text>')


def arrow(d, dash=False):
    da = ' stroke-dasharray="5 4"' if dash else ""
    return f'<path d="{d}" fill="none" stroke="#9A9DA2" stroke-width="1.5"{da} marker-end="url(#ah)"/>'


def line(d):
    return f'<path d="{d}" fill="none" stroke="#9A9DA2" stroke-width="1.5"/>'


def lbl(x, y, s, anchor="start", halo=False):
    return text(x, y, s, "lbl", anchor, halo=halo)


def rule(y, x1=PAD, x2=W - PAD):
    return f'<line x1="{x1}" y1="{y}" x2="{x2}" y2="{y}" stroke="#2C2E33"/>'


def pill(x, y, label, color, size=11, h=17, anchor="start"):
    """A small badge. Returns (svg, width). x is the left edge, or the right edge with anchor="end"."""
    w = int(len(label) * cw(size) + 12)
    x0 = x - w if anchor == "end" else x
    return (f'<rect x="{x0:g}" y="{y:g}" width="{w}" height="{h}" rx="8.5" fill="#1F2125" stroke="{color}"/>'
            f'<text x="{x0 + w / 2:g}" y="{y + h / 2 + 3.8:g}" text-anchor="middle" font-size="{size}">{esc(label)}</text>'), w


def marker(cx, cy, n):
    """A numbered callout: a filled blue disc with the number in the card colour."""
    return (f'<circle cx="{cx:g}" cy="{cy:g}" r="9" fill="#38A7DA"/>'
            f'<text x="{cx:g}" y="{cy + 4.2:g}" text-anchor="middle" font-size="11" font-weight="600" fill="#17181A">{n}</text>')


def legend(y, items, w=W):
    """One line under a diagram that says what the border colours of the boxes mean."""
    out, x = [], PAD
    for kind, label in items:
        out.append(f'<rect x="{x}" y="{y - 9}" width="16" height="11" rx="3" fill="#1F2125" stroke="{KIND[kind]}"/>')
        out.append(lbl(x + 23, y, label))
        x += 23 + int(len(label) * cw(FS - 1)) + 26
    return "".join(out)


DEFS = ('<defs><marker id="ah" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto">'
        '<path d="M0 0L10 5L0 10z" fill="#9A9DA2"/></marker></defs>')


def diagram(h, title, desc, body, w=W):
    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" {ROOT_ATTRS} role="img" aria-labelledby="t d">
  <title id="t">{esc(title)}</title>
  <desc id="d">{esc(desc)}</desc>
  {DEFS}
  {card(h, w)}
{body}</svg>
"""


# ---- captures: the kit's scripts run on fixed input in a throwaway folder

ENV_KEEP = ("PATH", "TMPDIR", "LANG", "LC_ALL")
IDENT = ["-c", "user.name=Figures", "-c", "user.email=figures@example.invalid"]
FAKE_SHA = "4b2cfb5"
# The clock the captures run on. A `date` that answers +%s with this value is put in front of the kit's scripts, so a slow
# machine cannot move a rendered "2h13m" or "3h" to another minute. Every other date call goes to the real date.
NOW = 1797000000
CLOCK_DATE = """#!/bin/sh
case "$*" in
  "+%s"|"-u +%s") echo $FIXED_NOW ;;
  *) exec "$REAL_DATE" "$@" ;;
esac
"""


def clock_env(sb, env):
    """env with PATH and FIXED_NOW set so that date +%s answers NOW."""
    d = sb.tmp / "clock-bin"
    d.mkdir(exist_ok=True)
    (d / "date").write_text(CLOCK_DATE)
    (d / "date").chmod(0o755)
    e = dict(env)
    e.update(PATH=f"{d}:{e['PATH']}", FIXED_NOW=str(NOW), REAL_DATE=shutil.which("date"))
    return e


class Sandbox:
    """A temp folder with a fake HOME and a clean environment for the kit's scripts."""

    def __init__(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="make-figures."))
        self.home = self.tmp / "home"
        self.home.mkdir()
        self.env = {k: v for k, v in os.environ.items() if k in ENV_KEEP}
        self.env.update(HOME=str(self.home), GIT_CONFIG_GLOBAL="/dev/null", GIT_CONFIG_NOSYSTEM="1", NO_COLOR="1")

    def run(self, args, cwd=None, inp=None, env=None):
        e = dict(self.env)
        e.update(env or {})
        r = subprocess.run(args, cwd=cwd or self.tmp, env=e, input=inp, capture_output=True, text=True)
        return r.returncode, (r.stdout + r.stderr)

    def repo(self, name):
        d = self.tmp / name
        d.mkdir()
        subprocess.run(["git", *IDENT, "init", "-q", "-b", "main"], cwd=d, env=self.env, check=True,
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        return d

    def norm(self, s, repo_names=None):
        """Fixed values for everything that differs between machines and runs."""
        s = s.replace(str(ROOT), "/Users/you/project-scaffold")
        for name, shown in (repo_names or {}).items():
            s = s.replace(str(self.tmp / name), shown)
        s = s.replace(str(self.home), "/Users/you")
        s = re.sub(r"scaffold-\d{8}-\d{6}", "scaffold-20261214-012034", s)
        # The kit commit is part of the version line, and only when the folder is a git checkout: fix it.
        s = re.sub(r"(?m)^(kit version:\s+|installed:\s+)(\S+)(?: [0-9a-f]{7,40})?$", lambda m: f"{m.group(1)}{m.group(2)} {FAKE_SHA}", s)
        s = re.sub(r"Kit version ([0-9][^ ,]*)(?: [0-9a-f]{7,40})?(?=[,.])", lambda m: f"Kit version {m.group(1)} {FAKE_SHA}", s)
        return s

    def close(self):
        shutil.rmtree(self.tmp, ignore_errors=True)


def render_status_lines(sb):
    """Runs the status line on fixed inputs and returns {name: [line, ...]}."""
    home = sb.home
    (home / ".claude" / "lib").mkdir(parents=True)
    app = sb.repo("my-app")
    subprocess.run(["git", "checkout", "-q", "-b", "feat/search"], cwd=app, env=sb.env, check=True)
    (app / "README.md").write_text("my-app\n")
    for a in (["add", "README.md"], ["commit", "-q", "-m", "init"]):
        subprocess.run(["git", *IDENT, *a], cwd=app, env=sb.env, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    (app / "notes.txt").write_text("untracked\n")

    now = NOW
    def rl(h5, h5_s, d7, d7_s):
        return {"five_hour": {"used_percentage": h5, "resets_at": now + h5_s},
                "seven_day": {"used_percentage": d7, "resets_at": now + d7_s}}
    sub_rl = rl(31, 2 * 3600 + 13 * 60 + 30, 12, 2 * 86400 + 23 * 3600 + 30 * 60)
    base = {
        "model": {"display_name": "Opus 5.5"},
        "effort": {"level": "medium"},
        "workspace": {"current_dir": str(app)},
        "cwd": str(app),
        "session_id": "s1",
        "cost": {"total_cost_usd": 4.82, "total_lines_added": 212, "total_lines_removed": 38, "total_duration_ms": 47 * 60000},
        "context_window": {"used_percentage": 8, "context_window_size": 1000000},
        "pr": {"number": 12, "review_state": "approved"},
    }
    fixtures = {
        "hero": {**base, "prompt_cache": {"warm": True, "hit_ratio": 0.94, "expires_at": now + 51 * 60 + 30}, "rate_limits": sub_rl},
        "sub": {**base, "rate_limits": sub_rl},
        "gateway": {**base, "rate_limits": {"spend_limit": {
            "used_percentage": 62, "used_usd": 31, "limit_usd": 50, "period": "monthly"}}},
        "payg": {**base},
        # A payload without cost, pull request or usage: the line when Claude Code sends none of them. Nobody has captured when
        # that happens in a real session, so the figure does not say.
        "start": {"model": base["model"], "effort": base["effort"], "workspace": base["workspace"], "cwd": str(app),
                  "session_id": "s2", "context_window": {"used_percentage": 0, "context_window_size": 1000000}},
        # Nearly out: context, limits and cost in the red, changes requested, cold cache.
        "late": {**base, "effort": {"level": "high"}, "pr": {"number": 12, "review_state": "changes_requested"},
                 "cost": {"total_cost_usd": 61.4, "total_lines_added": 1840, "total_lines_removed": 402,
                          "total_duration_ms": (6 * 60 + 12) * 60000},
                 "context_window": {"used_percentage": 83, "context_window_size": 1000000},
                 "prompt_cache": {"warm": False},
                 "rate_limits": rl(91, 25 * 60 + 30, 64, 86400 + 3600 + 30 * 60)},
    }
    env = clock_env(sb, sb.env)
    for k in ("CC_MONTH_BUDGET", "CC_STATUS_USAGE", "CC_STATUS_KUBE", "CC_STATUS_GIT", "CC_TOP_MODELS"):
        env.pop(k, None)
    cost = home / ".claude" / "lib" / "statusline-cost.sh"
    lines = {}
    for name, data in fixtures.items():
        if cost.exists():
            cost.unlink()
        if name == "payg":
            cost.write_text('echo "0 8.5 2 3.25 60 82 +40 120.5"\n')
        r = subprocess.run(["bash", str(SCRIPT)], cwd=app, env=env, input=json.dumps(data), capture_output=True, text=True)
        lines[name] = (r.stdout + r.stderr).split("\n")
    # Without jq: a PATH with nothing on it but bash.
    nojq = sb.tmp / "nojq-bin"
    nojq.mkdir()
    for tool in ("bash", "cat"):
        (nojq / tool).symlink_to(shutil.which(tool))
    env["PATH"] = str(nojq)
    r = subprocess.run([str(nojq / "bash"), str(SCRIPT)], cwd=app, env=env, input="{}", capture_output=True, text=True)
    lines["nojq"] = (r.stdout + r.stderr).split("\n")
    return lines


def cap_install():
    """install.sh on a clean home, then --check and --update after two changes, then the trees of home and of repos."""
    sb = Sandbox()
    try:
        inst = str(ROOT / "install.sh")
        c = {}
        c["install"] = sb.norm(sb.run(["bash", inst])[1])
        scout = sb.home / ".claude" / "agents" / "scout.md"
        scout.write_text(scout.read_text() + "\n# my change\n")
        (sb.home / ".claude" / "skills" / "pickup" / "SKILL.md").unlink()
        code, out = sb.run(["bash", inst, "--check"])
        c["check"], c["check_exit"] = sb.norm(out), code
        code, out = sb.run(["bash", inst, "--update"])
        c["update"], c["update_exit"] = sb.norm(out), code
        c["home_files"] = sorted(sb.norm(str(p.relative_to(sb.home))) for p in sb.home.rglob("*") if p.is_file())
        # Which size brings which file: one fresh repo per flag.
        npj = str(ROOT / "new-project.sh")
        sets = {}
        for flag in ("default", "--docs", "--personas", "--golden", "--run"):
            name = "repo" + re.sub(r"\W", "", flag)
            d = sb.repo(name)
            # --run checks that gh exists; the script only copies files, so a stub is enough.
            stub = sb.tmp / "ghstub"
            stub.mkdir(exist_ok=True)
            (stub / "gh").write_text("#!/bin/sh\nexit 0\n")
            (stub / "gh").chmod(0o755)
            code, out = sb.run(["bash", npj] + ([] if flag == "default" else [flag]) + [str(d)],
                               env={"PATH": f"{stub}:{sb.env['PATH']}"})
            if code != 0:
                sys.exit(f"make-figures.py: new-project.sh {flag} exited {code}: {out}")
            sets[flag] = sorted(str(p.relative_to(d)) for p in d.rglob("*") if p.is_file() and ".git" not in p.relative_to(d).parts)
        c["repo_files"] = sets
        return c
    finally:
        sb.close()


def hook_run(sb, tokens, idle_min=0, sid="x", extra=None):
    """Runs session-bloat-warn.sh on a transcript whose last reply is tokens big and idle_min old. Returns the output."""
    ts = time.strftime("%Y-%m-%dT%H:%M:%S.000Z", time.gmtime(NOW - idle_min * 60))
    tp = sb.tmp / f"t-{sid}.jsonl"
    usage = {"input_tokens": 1200, "cache_read_input_tokens": tokens - 1200 - 6100, "cache_creation_input_tokens": 6100}
    tp.write_text(json.dumps({"type": "assistant", "timestamp": ts, "message": {"model": "claude-test", "usage": usage}}) + "\n")
    (sb.tmp / "tmp").mkdir(exist_ok=True)
    env = clock_env(sb, {**sb.env, "TMPDIR": str(sb.tmp / "tmp")})
    env.update(extra or {})
    return sb.run(["bash", str(ROOT / "kit" / "hooks" / "session-bloat-warn.sh")],
                  inp=json.dumps({"transcript_path": str(tp), "session_id": sid}), env=env)[1]


def cap_hooks():
    sb = Sandbox()
    try:
        c = {"ladder": []}
        for i, k in enumerate((152000, 205300, 262000, 318000)):
            o = json.loads(hook_run(sb, k, sid=f"ladder{i}"))
            c["ladder"].append(o["systemMessage"])
        c["idle"] = json.loads(hook_run(sb, 205300, idle_min=190, sid="idle", extra={"CC_PRICE_PER_MTOK": "18.75"}))["systemMessage"]
        c["idle_free"] = json.loads(hook_run(sb, 205300, idle_min=190, sid="idle2"))["systemMessage"]
        return c
    finally:
        sb.close()


FAKE_GH = """#!/usr/bin/env bash
# A fake gh for gate.sh: the url of the PR, the one GraphQL answer, and the two feeds of the approval label, from files in $FAKE_GH_DIR.
case "$1" in
  pr) echo '{"url":"https://github.com/acme/app/pull/12"}' ;;
  api) case "$*" in *graphql*) cat "$FAKE_GH_DIR/pr.json" ;; *events*) cat "$FAKE_GH_DIR/events.json" ;; *activity*) cat "$FAKE_GH_DIR/activity.json" ;; esac ;;
esac
"""
HEAD_A = "4f2a9c1d8e7b6a5f4e3d2c1b0a9f8e7d6c5b4a39"
HEAD_B = "9b1e0c7d8e7b6a5f4e3d2c1b0a9f8e7d6c5b4a39"


def check(name, status="COMPLETED", conclusion="SUCCESS"):
    return {"__typename": "CheckRun", "name": name, "status": status, "conclusion": conclusion, "startedAt": "2026-12-14T09:00:00Z",
            "completedAt": "2026-12-14T09:02:00Z", "checkSuite": {"app": {"slug": "github-actions"},
            "workflowRun": {"databaseId": 1, "event": "pull_request", "workflow": {"databaseId": 7}}}}


def cap_gate():
    """gate.sh against a fake gh, one scenario per verdict. Returns [(comment, output line(s), exit code)]."""
    sb = Sandbox()
    try:
        d = sb.tmp / "gh"
        (d / "bin").mkdir(parents=True)
        gh = d / "bin" / "gh"
        gh.write_text(FAKE_GH)
        gh.chmod(0o755)
        # The scripts run from a repo of their own, so the gate.conf path in the output reads like a user's.
        repo = sb.tmp / "repo" / ".claude"
        repo.mkdir(parents=True)
        for f in ("gate.sh", "gate.conf"):
            shutil.copy(ROOT / "template-run" / ".claude" / f, repo / f)
        gate = str(repo / "gate.sh")
        green = [check("test"), check("ci-ok")]

        def scenario(comment, pr_over=None, env=None, events=None, activity=None, expect="4f2a9c1", cmd=None):
            pr = {"state": "OPEN", "headRefOid": HEAD_A, "headRefName": "feat/search", "isCrossRepository": False,
                  "labels": [], "mergeStateStatus": "CLEAN", "statusCheckRollup": green}
            pr.update(pr_over or {})
            # The gate asks GraphQL once: the PR fields, the labels and the checks of the head commit come in one answer.
            rollup, labels = pr.pop("statusCheckRollup"), pr.pop("labels")
            pr["labels"] = {"totalCount": len(labels), "nodes": labels}
            pr["commits"] = {"nodes": [{"commit": {"oid": pr["headRefOid"], "statusCheckRollup": {"contexts": {
                "pageInfo": {"hasNextPage": False, "endCursor": "c1"}, "nodes": rollup}}}}]}
            (d / "pr.json").write_text(json.dumps({"data": {"repository": {"pullRequest": pr}}}))
            (d / "events.json").write_text(json.dumps(events or []))
            (d / "activity.json").write_text(json.dumps(activity or []))
            e = {"PATH": f"{d / 'bin'}:{sb.env['PATH']}", "FAKE_GH_DIR": str(d)}
            # The examples show a good setup: CI_CHECK is set unless a scenario is about another value.
            e["CI_CHECK"] = "ci-ok"
            e.update(env or {})
            code, out = sb.run(["bash", gate, "12", expect], env=e)
            return {"comment": comment, "cmd": cmd or "", "out": [x for x in out.split("\n") if x], "exit": code}

        lab = {"name": "approved"}
        push = [{"ref": "refs/heads/feat/search", "after": HEAD_A, "timestamp": "2026-12-14T09:10:00Z"}]
        sc = {}
        sc["green"] = scenario("all checks pass")
        sc["red"] = scenario("a check failed", {"statusCheckRollup": [check("test", conclusion="FAILURE"), check("ci-ok", conclusion="FAILURE")]})
        sc["pending"] = scenario("still running", {"statusCheckRollup": [check("test"), check("ci-ok", "IN_PROGRESS", "")]})
        sc["moved"] = scenario("the PR got a commit after the review", {"headRefOid": HEAD_B})
        sc["typo"] = scenario("CI_CHECK=ci_ok, a typo for ci-ok", {"statusCheckRollup": [check("ci-ok"), check("lint"), check("test")]},
                              env={"CI_CHECK": "ci_ok"})
        sc["missing"] = scenario("CI_CHECK=ci-ok CI_APPROVAL_LABEL=approved, label not on the PR", env={"CI_CHECK": "ci-ok", "CI_APPROVAL_LABEL": "approved"})
        sc["stale"] = scenario("the label is older than the last push", {"labels": [lab]},
                               env={"CI_CHECK": "ci-ok", "CI_APPROVAL_LABEL": "approved"}, activity=push,
                               events=[{"event": "labeled", "label": lab, "created_at": "2026-12-14T09:05:00Z"}])
        sc["approved"] = scenario("the label was added after the last push", {"labels": [lab]},
                                  env={"CI_CHECK": "ci-ok", "CI_APPROVAL_LABEL": "approved"}, activity=push,
                                  events=[{"event": "labeled", "label": lab, "created_at": "2026-12-14T09:20:00Z"}])
        for k, v in sc.items():
            v["out"] = [sb.norm(x.replace(str((sb.tmp / "repo").resolve()), "/Users/you/project")) for x in v["out"]]
        return sc
    finally:
        sb.close()


def wrap(s, n):
    out, cur = [], ""
    for wd in s.split():
        if cur and len(cur) + 1 + len(wd) > n:
            out.append(cur)
            cur = wd
        else:
            cur = (cur + " " + wd).strip()
    return out + ([cur] if cur else [])


def mbox(cx, y, lines, kind="n", size=12, w=None, pad=14, lh=None, align="middle"):
    """A box with several centred lines. Returns (svg, height)."""
    lh = lh or size + 5
    h = int(len(lines) * lh + 2 * 9 - (lh - size) + 2)
    w = w or int(max(len(l) for l in lines) * cw(size) + 2 * pad)
    x = cx - w / 2
    out = [f'<rect x="{x:g}" y="{y:g}" width="{w:g}" height="{h}" rx="6" fill="#1F2125" stroke="{KIND[kind]}"/>']
    for i, l in enumerate(lines):
        ty = y + 9 + size - 2 + i * lh
        tx = cx if align == "middle" else x + pad
        out.append(f'<text x="{tx:g}" y="{ty:g}" text-anchor="{align}" font-size="{size}">{esc(l)}</text>')
    return "".join(out), h


# ---- the hero and the status line figure

ROWS = [
    ("scout", "haiku", [("reads 14 files, hands back 9 lines with file:line", "")]),
    ("implementer", "sonnet", [("own worktree, tests first, opens PR #12", "")]),
    ("reviewer", "sonnet", [("fresh context, while CI runs, as meticulous-qa and security-reviewer: ", ""), ("pass", "g"), (", ", ""), ("pass", "g")]),
    ("ci-green.sh", "script", [("waits for CI: ", ""), ("GREEN", "g"), (" on ", ""), ("4f2a9c1", "d")]),
    ("gate.sh", "script", [("GREEN", "g"), (", and the head is still the ", ""), ("4f2a9c1", "d"), (" the reviewer saw", "")]),
    ("main session", "opus", [("merges PR #12, notes what is open in the log", "")]),
]


def status_text(x, y, line):
    return runs(x, y, ansi_parts(line))


def fig_session(L):
    y, body = 44, ""
    body += text(PAD, y, ">", "k b") + text(PAD + 2 * CW, y, "Add search to the orders page. One review at the end, merge on green.") + "\n"
    y += 34
    for name, model, what in ROWS:
        body += text(PAD, y, name, "b") + text(PAD + 132, y, model, "d") + runs(PAD + 200, y, what) + "\n"
        y += 24
    y += 6
    body += rule(y - 10) + "\n"
    y += 14
    body += status_text(PAD, y, L["hero"][0]) + "\n"
    y += 22
    body += status_text(PAD, y, L["hero"][1]) + "\n"
    h = y + 26
    return diagram(
        h, "A Claude Code session with the scaffold",
        "The main session gets one request. scout reads 14 files on a cheap model and hands back 9 lines. implementer builds in its own "
        "worktree and opens a pull request. A fresh reviewer reviews as two personas while CI runs. ci-green.sh waits for CI. gate.sh "
        "confirms CI is green on the commit the reviewer saw. The main session merges. Its status line shows the model, the branch, the "
        "pull request, the lines changed, the session time, the context at 8 percent, the 5-hour and weekly limits and the prompt cache.",
        body)


def fig_statusline(L):
    y2, b2 = 40, ""
    b2 += status_text(PAD, y2, L["sub"][0]) + "\n"
    y2 += 20
    b2 += text(PAD, y2, "Line 1 is the same for everyone: model, effort, folder, branch, pull request, changed lines, session time.", "lbl") + "\n"
    y2 += 22
    for cap, key in [
        ("Pro, Max or Ultra: how much of the 5-hour and weekly limit is used", "sub"),
        ("Behind a Claude apps gateway: how much of the spend limit is used", "gateway"),
        ("API key or pay per use: dollars for this session, and with ccusage also today against the week", "payg"),
    ]:
        b2 += rule(y2 - 4) + "\n"
        y2 += 20
        b2 += text(PAD, y2, cap, "lbl") + "\n"
        y2 += 22
        b2 += status_text(PAD, y2, L[key][1]) + "\n"
        y2 += 24
    h = y2 - 2
    return diagram(
        h, "The status line for three ways of paying",
        "Line 1 shows model, effort, folder, branch, pull request, changed lines and session time. Line 2 shows the context size and then "
        "usage: on Pro, Max or Ultra the 5-hour and weekly limits, behind a Claude apps gateway the spend limit, and with an API key or pay per use "
        "the dollars for the session and, with ccusage, for today against the week.",
        b2)


# ---- the diagrams

def fig_daily_flow():
    w, cx, g, b = 740, 370, 24, []
    ys, y = {}, 28
    for k in "AB":
        ys[k] = y
        y += 34 + g
    dy = y + 36
    y = dy + 36 + g
    ys["D"] = ys["E"] = y
    y += 34 + 32
    for k in "FGHI":
        ys[k] = y
        y += 34 + g
    t = {"A": "You describe the task", "B": "Coordinator plans and decides",
         "D": "scout or analyst reads and returns conclusions", "E": "Coordinator looks it up itself",
         "F": "Coordinator builds with tests first", "G": "Review at the end if large or a risk path",
         "H": "Fix, push, open the PR", "I": "Decisions and open work noted"}
    kinds = {"A": "human", "G": "review"}
    dcx, ecx = 28 + bw(t["D"]) / 2, w - 28 - bw(t["E"]) / 2
    for k in "ABFGHI":
        b.append(box(cx, ys[k], t[k], kinds.get(k, "n")))
    b.append(box(dcx, ys["D"], t["D"], "helper"))
    b.append(box(ecx, ys["E"], t["E"]))
    b.append(diamond(cx, dy, "Is there a lot to read?", 150, 36))
    b.append(arrow(f"M{cx} {ys['A'] + 34} V{ys['B']}"))
    b.append(arrow(f"M{cx} {ys['B'] + 34} V{dy - 36}"))
    b.append(arrow(f"M{cx - 150} {dy} H{dcx:g} V{ys['D']}"))
    b.append(arrow(f"M{cx + 150} {dy} H{ecx:g} V{ys['E']}"))
    b.append(lbl(cx - 160, dy - 8, "yes", "end"))
    b.append(lbl(cx + 160, dy - 8, "no"))
    jy = ys["D"] + 34 + 16
    b.append(arrow(f"M{dcx:g} {ys['D'] + 34} V{jy} H{cx} V{ys['F']}"))
    b.append(line(f"M{ecx:g} {ys['E'] + 34} V{jy} H{cx}"))
    for a, c in ("FG", "GH", "HI"):
        b.append(arrow(f"M{cx} {ys[a] + 34} V{ys[c]}"))
    h = ys["I"] + 34 + 20 + 28
    b.append(legend(h - 18, [("human", "you"), ("n", "coordinator"), ("helper", "helper agent"), ("wait", "decision"), ("review", "review")]))
    return diagram(
        h, "A normal working day with the kit",
        "You describe the task. The coordinator plans and decides. If there is a lot to read, scout or analyst reads and returns "
        "conclusions. If not, the coordinator looks it up itself. Either way the coordinator then builds with tests first, "
        "asks for one review at the end by one to three personas if the change is large or touches a risk path, fixes any findings, pushes and opens the PR, and notes decisions and open work in the progress log.",
        "\n".join(b) + "\n", w)


def fig_personas():
    w, cx, g, b = 780, 240, 24, []
    steps = [("A", "Brief, written by a human", "human"), ("B", "Product lead: PRD and tickets", "n"),
             ("C", "Review of requirements", "review"), ("D", "Architect: slice plan", "n"),
             ("E", "Review of the plan", "review")]
    ys, y = {}, 28
    for k, _, _ in steps:
        ys[k] = y
        y += 34 + g
    dy = y + 36
    y = dy + 36 + g
    ys["H"] = ys["G"] = y
    y += 34 + g
    ys["I"] = y
    y += 34 + g
    ys["J"] = y
    ux = "UX designer: design brief and prototype"
    bld = "Build, slice by slice"
    gcx = cx + bw(bld) / 2 + 40 + bw(ux) / 2
    for k, s, kind in steps:
        b.append(box(cx, ys[k], s, kind))
    b.append(diamond(cx, dy, "prototype: yes?", 110, 36))
    b.append(box(cx, ys["H"], bld))
    b.append(box(gcx, ys["G"], ux))
    b.append(box(cx, ys["I"], "Review of the finished change", "review"))
    b.append(box(cx, ys["J"], "Sign-off against the acceptance criteria", "review"))
    for a, c in zip("ABCD", "BCDE"):
        b.append(arrow(f"M{cx} {ys[a] + 34} V{ys[c]}"))
    b.append(arrow(f"M{cx} {ys['E'] + 34} V{dy - 36}"))
    b.append(arrow(f"M{cx} {dy + 36} V{ys['H']}"))
    b.append(lbl(cx + 10, dy + 36 + 17, "no"))
    b.append(arrow(f"M{cx + 110} {dy} H{gcx:g} V{ys['G']}"))
    b.append(lbl(cx + 120, dy - 8, "yes"))
    b.append(arrow(f"M{gcx - bw(ux) / 2:g} {ys['G'] + 17} H{cx + bw(bld) / 2:g}"))
    b.append(arrow(f"M{cx} {ys['H'] + 34} V{ys['I']}"))
    b.append(arrow(f"M{cx} {ys['I'] + 34} V{ys['J']}"))
    h = ys["J"] + 34 + 20 + 28
    b.append(legend(h - 18, [("human", "a human"), ("n", "a persona writes"), ("review", "a review"), ("wait", "decision")]))
    return diagram(
        h, "How the review personas fit the process",
        "A human writes the brief. The product lead turns it into a PRD and tickets, and a review of requirements follows. The architect "
        "writes the slice plan, and a review of the plan follows. If the brief says prototype: yes, the UX designer writes a design brief "
        "and a prototype before the build; if not, the build starts at once. Builders build slice by slice, the finished change is reviewed, "
        "and sign-off checks it against the acceptance criteria.",
        "\n".join(b) + "\n", w)


def fig_adr():
    w, cx, b = 740, 370, []
    lx, rx = 250, 620
    b.append(f'<circle cx="{cx}" cy="34" r="6" fill="#E8E9EA"/>')
    b.append(arrow(f"M{cx} 40 V90"))
    b.append(lbl(cx + 12, 70, "Claude or a person writes it"))
    b.append(box(cx, 90, "Proposed", "wait", w=bw("Proposed", 40)))
    b.append(arrow(f"M{cx - 30} 124 V152 H{lx} V196"))
    b.append(arrow(f"M{cx + 30} 124 V152 H{rx} V196"))
    b.append(lbl(cx - 40, 146, "only a human accepts", "end"))
    b.append(lbl(cx + 40, 146, "only a human rejects", "start"))
    b.append(box(lx, 200, "Accepted", "review", w=bw("Accepted", 40)))
    b.append(box(rx, 200, "Rejected", "bad", w=bw("Rejected", 40)))
    # The amendment loop: a dated section at the end, the body is never rewritten.
    ex = lx + bw("Accepted", 40) / 2
    b.append(arrow(f"M{ex:g} 217 H{ex + 30:g} V184 H{lx + 28:g} V200"))
    for i, s in enumerate(("dated section at the end:", "## Amendment (YYYY-MM-DD)", "the body is never rewritten")):
        b.append(lbl(ex + 42, 190 + i * 15, s))
    b.append(arrow(f"M{lx} 234 V290"))
    b.append(lbl(lx + 12, 268, "a newer ADR replaces it"))
    sup = "Superseded by ADR-NNN"
    b.append(box(lx, 294, sup, "old", w=bw(sup, 40)))
    b.append(lbl(lx + bw(sup, 40) / 2 + 14, 315, "keeps its text, plus one line saying why"))
    b.append(legend(364, [("wait", "waits for a human"), ("review", "in force"), ("bad", "closed"), ("old", "replaced")]))
    return diagram(
        392, "The life of a decision record",
        "A decision record starts when Claude or a person writes it, with the status Proposed. Only a human accepts it, which makes it "
        "Accepted, or rejects it, which makes it Rejected. An accepted record is never rewritten: a later change is a dated Amendment "
        "section at the end. When a newer ADR replaces it, its status becomes Superseded by ADR-NNN and it keeps its text.",
        "\n".join(b) + "\n", w)


def frame(x1, y1, x2, y2, kw, cond):
    """A sequence diagram frame (par, opt): a tab with the keyword, then the condition."""
    kwidth = int(len(kw) * CW + 18)
    return (f'<rect x="{x1}" y="{y1}" width="{x2 - x1}" height="{y2 - y1}" rx="4" fill="none" stroke="#3A3D43"/>'
            f'<rect x="{x1}" y="{y1}" width="{kwidth}" height="20" rx="4" fill="#1F2125" stroke="#3A3D43"/>'
            f'<text x="{x1 + kwidth / 2:g}" y="{y1 + 14.5}" text-anchor="middle" fill="#E0B35A">{kw}</text>'
            f'<text x="{x1 + kwidth + 10}" y="{y1 + 14.5}" fill="#9A9DA2" font-size="{FS - 1}">{esc(cond)}</text>')


def fig_run_sequence():
    names = ["You", "Coordinator", "Implementer", "CI", "Reviewer"]
    X = {"You": 90, "Coordinator": 330, "Implementer": 590, "CI": 740, "Reviewer": 860}
    top, step = 16, 38
    parts = []
    y = [88]

    def msg(a, c, label, dash=False):
        x1, x2 = X[a], X[c]
        s = 6 if x2 > x1 else -6
        parts.append(arrow(f"M{x1 + s} {y[0]} H{x2 - s}", dash) + lbl((x1 + x2) / 2, y[0] - 7, label, "middle", True))
        y[0] += step

    fx1, fx2 = X["Coordinator"] - 50, X["Reviewer"] + 50
    msg("You", "Coordinator", "Read the handoff, run it")
    msg("Coordinator", "Implementer", "Ticket, worktree, builder rules")
    msg("Implementer", "CI", "Push, open the PR")
    msg("Implementer", "Coordinator", "PR number and head SHA", True)
    # the check is a step of its own: it says whether a reviewer is due
    cy = y[0] - step + 16
    cx, cwid = X["Coordinator"], 250
    parts.append(f'<rect x="{cx - cwid / 2:g}" y="{cy}" width="{cwid}" height="28" rx="4" fill="#1F2125" stroke="#3A3D43"/>'
                 f'<text x="{cx}" y="{cy + 18.5}" text-anchor="middle">review check: yes or no</text>')
    y[0] += 44
    # par: the default is a fresh reviewer at once, while CI runs
    ptop = y[0] - step + 20
    y[0] = ptop + 52
    msg("Coordinator", "CI", "ci-green.sh in the background")
    msg("CI", "Coordinator", "RESULT GREEN on that head", True)
    divy = y[0] - step + 24
    parts.append(f'<line x1="{fx1}" y1="{divy}" x2="{fx2}" y2="{divy}" stroke="#3A3D43" stroke-dasharray="5 4"/>')
    rtop = divy + 10
    y[0] = rtop + 52
    msg("Coordinator", "Reviewer", "Fresh reviewer, diff, personas")
    msg("Reviewer", "Coordinator", "Verdict per persona", True)
    rbot = y[0] - step + 20
    parts.append(frame(fx1 + 8, rtop, fx2 - 8, rbot, "opt", "a reviewer is due"))
    pbot = rbot + 10
    parts.append(frame(fx1, ptop, fx2, pbot, "par", "by default both start at once"))
    # opt: only when something is wrong
    otop = pbot + 20
    y[0] = otop + 52
    msg("Coordinator", "Implementer", "Fix it")
    msg("Implementer", "CI", "Push")
    ny = y[0] - step + 24
    nx, nw = X["Coordinator"] - 15, X["Reviewer"] - X["Coordinator"] + 30
    parts.append(f'<rect x="{nx}" y="{ny}" width="{nw}" height="28" rx="4" fill="#26241C" stroke="#E0B35A"/>'
                 f'<text x="{nx + nw / 2:g}" y="{ny + 18.5}" text-anchor="middle">CI again, then a new reviewer, or the check again</text>')
    obot = ny + 28 + 12
    parts.append(frame(fx1, otop, fx2, obot, "opt", "CI went red, or a finding blocks"))
    y[0] = obot + 36
    msg("Coordinator", "CI", "gate.sh pr sha")
    msg("CI", "Coordinator", "Exit 0, still the same head", True)
    msg("Coordinator", "You", "Merged, or ready to merge")
    h = y[0] - step + 30 + 22
    life = "".join(f'<line x1="{X[p]}" y1="{top + 32}" x2="{X[p]}" y2="{h - 36}" stroke="#3A3D43" stroke-dasharray="3 5"/>' for p in names)
    heads = "".join(box(X[p], top, p, "human" if p == "You" else "n", h=32, w=bw(p, 36)) for p in names)
    leg = (lbl(PAD, h - 14, "par: both happen, in either order. opt: only when it applies. The handoff can move the reviewer after CI is green.") )
    body = life + "\n" + heads + "\n" + "\n".join(parts) + "\n" + leg + "\n"
    return diagram(
        h, "Builder, reviewer, CI and gate on one pull request",
        "You tell the coordinator to read the handoff and execute it. The coordinator sends the implementer a ticket, a worktree and "
        "the builder rules. The implementer pushes and opens the PR and returns the PR number and head SHA. The coordinator runs the review "
        "check, which answers yes or no. Then, by default, two things happen at the same time: the coordinator runs ci-green.sh in the "
        "background and CI answers RESULT GREEN on that head, and, when a reviewer is due, a fresh reviewer gets the diff and the "
        "personas and returns a verdict per persona. When none is due, no reviewer starts. If the handoff says review after CI is green, "
        "the reviewer starts after the green result. Only if CI went red or a finding blocks, the implementer fixes it and pushes, CI "
        "runs again and a new reviewer looks at the new head, or, for a PR that had no review, the check runs again. Then the coordinator runs gate.sh with the PR and the SHA, CI answers "
        "exit 0 with the same head, and the coordinator hands the merge to you, or merges itself if allowed.",
        body)


# ---- terminal helpers

def wrap_text(s, n):
    """Wraps a terminal line at a space, the continuation lines indented two more than the first."""
    if len(s) <= n:
        return [s]
    ind = len(s) - len(s.lstrip(" "))
    out, cur = [], s
    while len(cur) > n:
        k = cur.rfind(" ", ind + 1, n + 1)
        if k <= ind:
            break
        out.append(cur[:k])
        cur = " " * (ind + 2) + cur[k + 1:]
    return out + [cur]


def wrap_json(s, n):
    """Wraps one line of compact JSON after a comma."""
    out = []
    while len(s) > n:
        k = s.rfind(",", 0, n)
        if k < 20:
            break
        out.append(s[:k + 1])
        s = "  " + s[k + 1:]
    return out + [s]


PREFIX = {"added:": "g", "updated:": "y", "skip (exists):": "d", "same:": "d", "differs:": "y", "missing:": "r", "yours:": "d"}


VERDICT_CLS = {"GREEN": "g", "PENDING": "y", "NO_CHECKS": "y", "CHECK_NOT_FOUND": "y"}


def json_parts(piece):
    m = re.search(r'"verdict":"(\w+)"', piece)
    if not m:
        return [(piece, "")]
    a, b = m.span(1)
    return [(piece[:a], ""), (piece[a:b], VERDICT_CLS.get(m.group(1), "r") + " b"), (piece[b:], "")]


def colorize(line):
    if line.startswith("# "):
        return [(line, "d")]
    """[(text, cls)] for a line of the kit's own output."""
    if line.startswith("$ "):
        return [("$", "k b"), (line[1:], "b")]
    if re.fullmatch(r"\[exit \d+\]", line):
        return [(line, "d")]
    for p, cls in PREFIX.items():
        if line.startswith(p):
            return [(p, cls), (line[len(p):], "d" if cls == "d" else "")]
    for p in ("What happened:", "What next:"):
        if line.startswith(p):
            return [(p, "b"), (line[len(p):], "")]
    if line.startswith("No ~/.claude/settings.json yet"):
        return [("No ~/.claude/settings.json yet", "y b"), (line[30:], "")]
    if line.startswith("…"):
        return [(line, "d")]
    return [(line, "")]


def collapse(lines, prefix, keep_head=3, keep_tail=1, min_run=6):
    """Long runs of lines that start with prefix become the first few, an ellipsis line and the last one."""
    out, i = [], 0
    while i < len(lines):
        j = i
        while j < len(lines) and lines[j].startswith(prefix):
            j += 1
        n = j - i
        if n >= min_run:
            out += lines[i:i + keep_head] + [f"… {n - keep_head - keep_tail} more {prefix} lines like these"] + lines[j - keep_tail:j]
            i = j
        elif n:
            out += lines[i:j]
            i = j
        else:
            out.append(lines[i])
            i += 1
    return out


def term(x, y, lines, size=12, lh=17, wrap=118, markers=None, mx=None):
    """Draws terminal lines from baseline y. markers: {line index: n}, drawn at mx with a dotted leader. Returns (svg, next y, ys)."""
    out, ys = [], {}
    for i, raw in enumerate(lines):
        pieces = wrap_text(raw, wrap) if not raw.startswith("{") else wrap_json(raw, wrap)
        for k, piece in enumerate(pieces):
            if raw.startswith("{"):
                parts = json_parts(piece)
            else:
                parts = colorize(piece) if k == 0 else [(piece, "")]
            out.append(runs(x, y, parts, size))
            if k == len(pieces) - 1:
                ys[i] = (y, len(piece.rstrip()))
            y += lh
    if markers:
        for i, n in markers.items():
            my, ln = ys[i]
            ex = x + ln * cw(size) + 10
            out.append(f'<line x1="{ex:g}" y1="{my - 4}" x2="{mx - 14:g}" y2="{my - 4}" stroke="#3A3D43" stroke-dasharray="1 4" stroke-linecap="round"/>')
            out.append(marker(mx, my - 4, n))
    return "".join(out), y, ys


def tight_h(y):
    return int(y + 14)


# ---- G: the install as you see it

def fig_install(C):
    lines = ["$ bash ~/project-scaffold/install.sh"] + collapse(C["install"].rstrip("\n").split("\n"), "added:")
    idx = {t: i for i, l in enumerate(lines) for t in ("What happened:", "No ~/.claude/settings.json yet", "What next:") if l.startswith(t)}
    mk = {idx["What happened:"]: 1, idx["No ~/.claude/settings.json yet"]: 2, idx["What next:"]: 3}
    body, y, _ = term(PAD, 40, lines, markers=mk, mx=W - 30)
    y += 6
    body += rule(y - 12)
    notes = ["A plain install never overwrites: a file that exists stays as it is.",
             "Only without a settings.json: the script lists what the kit's file sets before it writes it.",
             "Start a new Claude Code session, so it loads the agents, skills and hooks."]
    y += 8
    for n, s in enumerate(notes, 1):
        body += marker(PAD + 9, y - 4, n) + text(PAD + 28, y, s, "lbl", size=12)
        y += 22
    h = tight_h(y - 8)
    return diagram(
        h, "What install.sh prints on a clean home folder",
        "The output of bash install.sh on a machine without a Claude settings file. One added line per file, 30 in all, and before the settings.json line a list of what the kit's file sets. Then what happened: "
        "30 files added, none skipped, nothing overwritten, and the kit version. Then what to do next: restart Claude Code, optionally install ccusage, and the command for a new project.",
        body)


def fig_update(C):
    chk = collapse_same(C["check"].rstrip("\n").split("\n"))
    lines = ["$ bash ~/project-scaffold/install.sh --check"] + chk + [f"[exit {C['check_exit']}]", ""]
    lines += ["$ bash ~/project-scaffold/install.sh --update"] + C["update"].rstrip("\n").split("\n") + [f"[exit {C['update_exit']}]"]
    body, y, _ = term(PAD, 40, lines)
    h = tight_h(y - 4)
    return diagram(
        h, "Checking and updating the installed kit",
        "First bash install.sh --check, after one agent file was edited and one skill deleted: ten files are the same, one is missing, one "
        "differs, nothing is changed, and it exits 1 and names the update command. Then bash install.sh --update: your old copy of the "
        "changed file is saved in a backups folder, the missing skill is added, and it says to compare the old copy and restart Claude Code.",
        body)


def collapse_same(lines):
    out, run = [], []
    for l in lines + [None]:
        if l is not None and l.startswith("same:"):
            run.append(l)
            continue
        if len(run) >= 3:
            out.append(f"… {len(run)} same: lines")
        else:
            out += run
        run = []
        if l is not None:
            out.append(l)
    return out


# ---- B: the status line, annotated

LINE1 = ["model and effort", "folder", "branch, * means uncommitted changes", "pull request and its review state",
         "lines added and removed in this session", "session time"]
LINE2 = ["context: bar, percent used, window size", "the 5-hour limit and when it resets", "the weekly limit and when it resets",
         "prompt cache: share read from the cache, time left"]


def segments(parts):
    """Splits the runs of a status line at the dot separators. Returns [(start col, length)] and the plain text."""
    pl = "".join(s for s, _ in parts)
    segs, pos = [], 0
    for chunk in pl.split(" · "):
        segs.append((pos, len(chunk)))
        pos += len(chunk) + 3
    return segs, pl


def fig_statusline_notes(L):
    x0 = PAD
    body, n = "", 0
    ys1, ys2 = 78, 112
    for yy, key, up, count in ((ys1, 0, True, len(LINE1)), (ys2, 1, False, len(LINE2))):
        parts = ansi_parts(L["hero"][key])
        segs, pl = segments(parts)
        if len(segs) != count:
            sys.exit(f"make-figures.py: the status line has {len(segs)} fields on line {key + 1}, the figure has {count} notes for it: update LINE1 and LINE2")
        body += status_text(x0, yy, L["hero"][key]) + "\n"
        for s, ln in segs:
            n += 1
            xa, xb = x0 + s * CW, x0 + (s + ln) * CW
            xm = (xa + xb) / 2
            if up:
                by, my = yy - 18, yy - 40
                body += f'<path d="M{xa:g} {by + 4} V{by} H{xb:g} V{by + 4}" fill="none" stroke="#6B6F76"/>' + f'<line x1="{xm:g}" y1="{by}" x2="{xm:g}" y2="{my + 9}" stroke="#6B6F76"/>'
            else:
                by, my = yy + 9, yy + 31
                body += f'<path d="M{xa:g} {by - 4} V{by} H{xb:g} V{by - 4}" fill="none" stroke="#6B6F76"/>' + f'<line x1="{xm:g}" y1="{by}" x2="{xm:g}" y2="{my - 9}" stroke="#6B6F76"/>'
            body += marker(xm, my, n)
    y = ys2 + 58
    body += rule(y - 16)
    y += 12
    notes = LINE1 + LINE2
    half = 5
    for i, s in enumerate(notes):
        col, row = divmod(i, half)
        nx = PAD if col == 0 else 480
        body += marker(nx + 9, y + row * 25 - 4, i + 1) + text(nx + 28, y + row * 25, s, size=13)
    y += half * 25 + 4
    body += rule(y - 10)
    y += 14
    body += text(PAD, y, "Other states you will see", "b") + "\n"
    y += 26
    for lab, key, cnt in (("when Claude Code sends no cost, pull request or usage yet", "start", 2),
                          ("nearly out: context over 80%, the limit nearly used, changes requested, cache cold", "late", 2),
                          ("without jq: the whole status line is one line", "nojq", 1)):
        body += text(PAD, y, lab, "lbl") + "\n"
        y += 22
        for i in range(cnt):
            body += status_text(PAD, y, L[key][i]) + "\n"
            y += 22
        y += 8
    h = y - 2
    return diagram(
        h, "The status line, field by field",
        "The two lines of the status line for a Pro, Max or Ultra session. Line 1 has six fields: 1 model and effort, 2 folder, 3 branch, where a star means "
        "uncommitted changes, 4 the pull request and its review state, 5 lines added and removed, 6 session time. Line 2 has four: 7 the context bar, "
        "percent used and window size, 8 the 5-hour limit and when it resets, 9 the weekly limit and when it resets, 10 the prompt cache, with the share "
        "read from the cache and the time left. Below, the same line when Claude Code sends no cost, pull request or usage yet, when it is nearly out, and without jq.",
        body)


# ---- A: what lands where

BADGE = {"default": "human", "--docs": "helper", "--personas": "old", "--run": "review", "--golden": "wait", "all": "n"}
HOME_ORDER = ["agents", "personas", "skills", "hooks", "output-styles", "lib", "statusline-command.sh", "settings.json", "settings.scaffold.json", "scaffold-version", "scaffold-manifest", "backups"]
HOME_NOTES = {"agents": "helpers Claude starts", "personas": "reviewer and planner roles", "skills": "typed as /handoff and /pickup", "hooks": "run by Claude Code", "output-styles": "installed, off until you pick it",
              "lib": "status line, review check", "statusline-command.sh": "the status line", "scaffold-version": "which kit this came from",
              "scaffold-manifest": "what the kit put here"}
HOME_LATER = {"settings.scaffold.json": "if you had a settings.json", "backups": "after install.sh --update"}


def nest(paths):
    t = {}
    for p in paths:
        d = t
        for part in p.split("/"):
            d = d.setdefault(part, {})
    return t


def count_files(t):
    return sum(count_files(v) if v else 1 for v in t.values())


def tree_rows(t, indent=0, collapse_at=None, badges=None, prefix="", order=None):
    """Rows (indent, name, is_dir, path, n_files) in the order of order, then directories after files? No: files first, then dirs."""
    rows = []
    names = sorted(t, key=lambda k: (bool(t[k]), k.lower()))
    if order:
        names = sorted(t, key=lambda k: order.index(k) if k in order else len(order))
    for k in names:
        path = prefix + k
        if t[k]:
            n = count_files(t[k])
            sets = {badges(p) for p in all_files(t[k], path + "/")} if badges else set()
            if collapse_at and n >= collapse_at and len(sets) == 1:
                rows.append((indent, k + "/", True, path, n))
            else:
                rows.append((indent, k + "/", True, path, 0))
                rows += tree_rows(t[k], indent + 1, collapse_at, badges, path + "/")
        else:
            rows.append((indent, k, False, path, 0))
    return rows


def all_files(t, prefix=""):
    out = []
    for k, v in t.items():
        out += all_files(v, prefix + k + "/") if v else [prefix + k]
    return out


def fig_tree(C):
    # Home: the real files, with the later ones named by their folder or file.
    home = [p[len(".claude/"):] for p in C["home_files"] if p.startswith(".claude/")]
    ht = nest(home)
    ht["settings.scaffold.json"] = {}
    rows = []
    for k in sorted(ht, key=lambda k: HOME_ORDER.index(k) if k in HOME_ORDER else 99):
        if k == "skills":
            rows.append((1, "skills/", True, "skills", 0))
            for sk, sv in sorted(ht[k].items()):
                rows.append((2, f"{sk}/" + "/".join(sv), False, f"skills/{sk}", 0))
        elif ht[k]:
            rows.append((1, k + "/", True, k, 0))
            if k != "backups":
                for fk in sorted(ht[k], key=lambda n: (bool(ht[k][n]), n.lower())):
                    if ht[k][fk]:
                        rows.append((2, f"{fk}/", True, f"{k}/{fk}", 0))
                    else:
                        rows.append((2, fk, False, f"{k}/{fk}", 0))
        else:
            rows.append((1, k, False, k, 0))
    left = [(0, "~/.claude/", True, "", 0)] + rows
    # Repo: which flag brings which file.
    sets = C["repo_files"]
    flags = {}
    for flag, files in sets.items():
        for f in files:
            flags.setdefault(f, set()).add(flag)

    # The claims in the footer and the description, derived from the real runs: if the kit changes, the figure stops building.
    only_pers = [f for f in sets["--personas"] if not (f.startswith("docs/personas/") or f == ".claude/scaffold-version")]
    if only_pers:
        sys.exit(f"make-figures.py: --personas alone also adds {only_pers}: the figure says it adds only docs/personas/ and scaffold-version")
    gone = [f for f in sets["--docs"] if f not in sets["--run"] and f != ".claude/scaffold-version"]
    if gone:
        sys.exit(f"make-figures.py: --run does not add {gone} that --docs adds: the figure says --run brings the docs too")
    pers_in_run = [f for f in sets["--run"] if f.startswith("docs/personas/")]
    if pers_in_run:
        sys.exit(f"make-figures.py: --run adds {pers_in_run}: the figure says --run leaves the personas out of the repo")

    golden_in_run = [f for f in sets["--golden"] if f in sets["--run"] and f not in sets["default"]]
    if golden_in_run:
        sys.exit(f"make-figures.py: --run also adds {golden_in_run} that --golden adds: the figure says --run does not bring the golden cases")

    def badge_of(f):
        """Every flag that brings the file, in the order default, --docs, --personas, --run. A file all four bring says "all".
        --golden is shown only on the files that no other flag brings: it composes with every flag, so on the others it would say nothing."""
        fl = flags[f]
        if fl == {"--golden"}:
            return ("--golden",)
        fl = fl - {"--golden"}
        if len(fl) == len(sets) - 1:
            return ("all",)
        return tuple(x for x in ("default", "--docs", "--personas", "--run") if x in fl)

    rt = nest(sorted(flags))
    rrows = [(0, "my-app/", True, "", 0)]
    rrows += tree_rows(rt, 1, collapse_at=5, badges=badge_of)
    # .claude/ comes before docs/ and CLAUDE.md before both: keep the order of the tree as built, but files of the root first.
    at = [i for i, r in enumerate(rrows) if r[3] == ".claude/scaffold-version"][0]
    rrows.insert(at + 1, (2, "scaffold-CLAUDE.md", False, "later:scaffold-CLAUDE", 0))
    lh, top = 21, 108
    nrows = max(len(left), len(rrows))
    py2 = top + nrows * lh + 6
    h = py2 + 102
    L_X, L_W, R_X, R_W = PAD, 424, 472, 440
    body = ""
    for px, pw, title, sub in ((L_X, L_W, "Once per machine", "bash install.sh"), (R_X, R_W, "Per repo", "bash new-project.sh [flag] <repo>")):
        body += f'<rect x="{px}" y="20" width="{pw}" height="{py2 - 20}" rx="8" fill="none" stroke="#2C2E33"/>'
        body += text(px + 16, 46, title, "b", size=14) + text(px + 16, 66, sub, "c", size=12) + rule(78, px + 16, px + pw - 16) + "\n"
    # left tree
    def row_text(px, i, indent, name, is_dir, dim):
        x = px + 16 + indent * 16
        y = top + i * lh
        cls = "d" if (dim or is_dir) else ""
        return text(x, y, name, cls if not is_dir else ("d b" if not dim else "d")), y
    for i, (ind, name, is_dir, path, n) in enumerate(left):
        dim = path in HOME_LATER
        s, y = row_text(L_X, i, ind, name, is_dir, dim)
        body += s
        note = HOME_NOTES.get(path) or HOME_LATER.get(path)
        if note:
            body += text(L_X + L_W - 14, y, note, "d" if dim else "c", "end", size=11) 
    for i, (ind, name, is_dir, path, n) in enumerate(rrows):
        later = path.startswith("later:")
        s, y = row_text(R_X, i, ind, name, is_dir, later)
        body += s
        px_end = R_X + R_W - 14
        if later:
            body += text(px_end, y, "if you had a CLAUDE.md", "d", "end", size=11)
            continue
        if is_dir and not n:
            continue
        files = [path] if not is_dir else [f for f in flags if f.startswith(path + "/")]
        bs = badge_of(files[0])
        x = px_end
        for b_ in reversed(bs):
            svg, wd = pill(x, y - 13, b_, KIND[BADGE[b_]], anchor="end")
            body += svg
            x -= wd + 6
        if n:
            body += text(x - 4, y, f"{n} files", "d", "end", size=11)
    body += text(PAD, py2 + 26, "A badge names every flag that brings the file. --run brings the docs too.", "lbl", size=12)
    body += text(PAD, py2 + 46, "--personas alone adds only docs/personas/ and scaffold-version. default is new-project.sh with no flag.", "lbl", size=12)
    body += text(PAD, py2 + 66, "--golden adds only .claude/golden/ on top of the other files, and --run does not bring it.", "lbl", size=12)
    body += text(PAD, py2 + 86, "Faded lines appear later, when the situation calls for them.", "lbl", size=12)
    return diagram(
        h, "What install.sh and new-project.sh put where",
        "Two panels. Once per machine, install.sh puts six agents, the review personas, two skills, three hooks, one output style that is installed but not switched on, the status line and its cost script, the review check script, settings.json, a "
        "scaffold-version note and a scaffold-manifest list under ~/.claude. Later, backups appear after an update, and settings.scaffold.json when you already had settings. "
        "Per repo, new-project.sh puts CLAUDE.md and a progress log in the repo with no flag. The flag --docs adds the ADR folder, the brief template "
        "and the ADR check, --personas adds a copy of the review personas, and --run adds the handoff template, builder rules, the two CI scripts, gate.conf and the PR text check "
        "and brings the docs too. CLAUDE.md and the progress log come with the default, --docs and --run, "
        "and not with --personas alone, which adds only docs/personas/ and scaffold-version. The flag --golden adds the golden case runner and one example case, and --run does not bring them.",
        body)


# ---- C: the gate, from PR to verdict

def leaf(x, cy, label, kind, size=13):
    w = int(len(label) * cw(size) + 24)
    return (f'<rect x="{x}" y="{cy - 15}" width="{w}" height="30" rx="6" fill="#1F2125" stroke="{KIND[kind]}"/>'
            f'<text x="{x + 12}" y="{cy + 4.5:g}" font-size="{size}">{esc(label)}</text>'), w


def fig_gate(G):
    cx, LX, hh = 222, 440, 26
    rows = [  # label, the exit that leaves to the right, then the leaves
        ("PR open?", "no", [("CLOSED or MERGED, exit 1", "bad", "")]),
        ("Head is the SHA you passed?", "no", [("HEAD_MOVED, exit 1", "bad", "")]),
        ("A deciding check failed?", "yes", [("RED, exit 1", "bad", "deciding: the one check named in CI_CHECK,|or every check when CI_CHECK is not set")]),
        ("A deciding check still running?", "yes", [("PENDING, exit 3", "wait", "")]),
        ("A deciding check succeeded?", "no", [("CHECK_NOT_FOUND, exit 3", "wait", "CI_CHECK is set, no such check"),
                                                ("NO_CHECKS, exit 3", "wait", "no check ran, or all were skipped")]),
        ("CI_APPROVAL_LABEL set?", "no", [("GREEN, exit 0", "review", "")]),
        ("Label added after the last push?", "yes", [("GREEN, exit 0", "review", "")]),
    ]
    pitch, y0 = 80, 78
    b = [lbl(PAD, 30, "gate.sh runs these tests from the top. The first one that applies decides.")]
    cys = []
    for i, (label, side, leaves) in enumerate(rows):
        cy = y0 + i * pitch + (14 if i > 4 else 0) + (14 if i == 4 else 0)
        cys.append(cy)
        hw = int(len(label) * CW / 1.5 + 8)
        b.append(diamond(cx, cy, label, hw, hh))
        if i > 0:
            b.append(arrow(f"M{cx} {cys[i - 1] + hh} V{cy - hh}"))
        # the exit to the right
        if len(leaves) == 1:
            sv, wd = leaf(LX, cy, leaves[0][0], leaves[0][1])
            b.append(arrow(f"M{cx + hw} {cy} H{LX}"))
            b.append(sv)
            b.append(lbl(cx + hw + 10, cy - 7, side))
            note = leaves[0][2]
            for k, part in enumerate(note.split("|") if note else []):
                b.append(lbl(LX + wd + 14, cy - 3 + k * 14 + (0 if "|" in note else 4), part))
        else:
            bus = LX - 16
            b.append(line(f"M{cx + hw} {cy} H{bus}"))
            b.append(line(f"M{bus} {cy - 21} V{cy + 21}"))
            b.append(lbl(cx + hw + 10, cy - 7, side))
            for k, (lab, kind, note) in enumerate(leaves):
                ly = cy - 21 + k * 42
                sv, wd = leaf(LX, ly, lab, kind)
                b.append(arrow(f"M{bus} {ly} H{LX}"))
                b.append(sv)
                b.append(lbl(LX + wd + 14, ly + 4, note))
        if i < len(rows) - 1:
            b.append(lbl(cx + 8, cy + hh + 15, "yes" if side == "no" else "no"))
    # the last diamond: "no" goes down to NOT_APPROVED
    cy = cys[-1]
    ny = cy + hh + 44
    sv, wd = leaf(cx - 80, ny, "NOT_APPROVED, exit 1", "bad")
    b.append(arrow(f"M{cx} {cy + hh} V{ny - 15}"))
    b.append(lbl(cx + 8, cy + hh + 15, "no"))
    b.append(sv)
    b.append(lbl(cx - 80 + wd + 14, ny + 4, "approval state: missing, stale or unknown"))
    # the strip of real output
    y = ny + 44
    b.append(rule(y - 14))
    y += 8
    b.append(text(PAD, y, "Real output, run against a fake gh", "b"))
    y += 24
    G_LINES = [("green", "# all checks pass"), ("red", "# a check failed"), ("moved", "# the PR got a commit after the review"),
               ("missing", "# CI_CHECK=ci-ok CI_APPROVAL_LABEL=approved, and the label is not on the PR")]
    lines = ["$ .claude/gate.sh 12 4f2a9c1"]
    for key, comment in G_LINES:
        lines += [comment] + G[key]["out"] + [f"[exit {G[key]['exit']}]"]
    strip, y, _ = term(PAD, y, lines, size=11, lh=16, wrap=130)
    b.append(strip)
    h = tight_h(y)
    return diagram(
        h, "How gate.sh reaches a verdict",
        "gate.sh runs seven tests from the top, and the first one that applies decides. 1 Is the PR open? If not, the verdict is CLOSED or MERGED, exit 1. "
        "2 Is the head the SHA you passed? If not, HEAD_MOVED, exit 1. 3 Did a deciding check fail? Then RED, exit 1. Deciding means the one check named in "
        "CI_CHECK, or every check when it is not set. 4 Is a deciding check still running? Then PENDING, exit 3. 5 Did a deciding check succeed? If not, "
        "CHECK_NOT_FOUND, exit 3, when CI_CHECK is set and no check has that name, otherwise NO_CHECKS, exit 3. 6 Is CI_APPROVAL_LABEL set? If not, GREEN, "
        "exit 0. 7 Was the label added after the last push? If so GREEN, exit 0, otherwise NOT_APPROVED, exit 1, with the state missing, stale or unknown. "
        "Below the flow is the real output for a green PR, a red one, a moved head and a missing label.",
        "\n".join(b) + "\n")


# ---- D: leaving and coming back

def fig_handoff():
    w, b = W, []
    LC, MC, RC, LW = 168, 470, 772, 280
    b.append(text(PAD, 36, "Session 1", "b"))
    b.append(text(632, 36, "Session 2, fresh", "b"))
    b.append(lbl(632, 54, "empty context, nothing carried over"))
    s, h1 = mbox(LC, 64, ["work"], "n", w=LW)
    b.append(s)
    s, hh_ = mbox(LC, 120, ["/handoff"], "human", w=LW)
    b.append(s)
    b.append(arrow(f"M{LC} {64 + h1} V120"))
    outs = [["dated note, ends in Next:"], ["tells you what is uncommitted,", "commits nothing"]]
    yy = 178
    for o in outs:
        s, hh2 = mbox(LC, yy, o, "n", w=LW)
        b.append(s)
        yy += hh2 + 8
    b.append(line(f"M{LC} {120 + hh_} V178"))
    clr_y = yy + 14
    s, hc = mbox(LC, clr_y, ["/clear, quit or walk away"], "bad", w=LW)
    b.append(arrow(f"M{LC} {yy - 8} V{clr_y}"))
    b.append(s)
    # the right lane: what /pickup looks at (git, gh) sits under "Session 2, fresh" with it; the file is the one thing that crosses over
    gw = 136
    s, hg = mbox(RC - 72, 64, ["git:", "branch, changes,", "unpushed"], "helper", w=gw, pad=8)
    b.append(s)
    s, hgh = mbox(RC + 72, 64, ["gh:", "open PRs and", "their CI"], "helper", w=gw, pad=8)
    b.append(s)
    pk_y = 64 + max(hg, hgh) + 28
    s, pk_h = mbox(RC, pk_y, ["/pickup"], "human", w=LW)
    b.append(s)
    b.append(arrow(f"M{RC - 72} {64 + hg} V{pk_y}"))
    b.append(arrow(f"M{RC + 72} {64 + hgh} V{pk_y}"))
    # the file, level with /pickup, so the arrow between them is straight and centred
    fc = pk_y + pk_h / 2
    fh = 124
    fy = fc - fh / 2
    b.append(f'<rect x="336" y="{fy:g}" width="268" height="{fh}" rx="6" fill="#1F2125" stroke="{KIND["n"]}"/>')
    b.append(text(350, fy + 22, "PROGRESS.md", "b", size=12))
    b.append(rule(fy + 32, 350, 590))
    for yo, s_, c_ in ((54, "... The owner chose 3 tries,", "d"), (71, "not 5.", "d"), (95, "Next: check CI on PR 41, then ask for", ""), (112, "one review as meticulous-qa.", "")):
        b.append(text(350, fy + yo, s_, c_, size=11))
    b.append(arrow(f"M308 {120 + hh_ / 2:g} H336"))
    b.append(arrow(f"M604 {fc:g} H632"))
    s, r1 = mbox(RC, pk_y + pk_h + 28, ["report: where the log and", "reality disagree"], "n", w=LW)
    b.append(arrow(f"M{RC} {pk_y + pk_h} V{pk_y + pk_h + 28}"))
    b.append(s)
    y2 = pk_y + pk_h + 28 + r1 + 28
    s, r2 = mbox(RC, y2, ["proposes the first step,", "builds nothing yet"], "n", w=LW)
    b.append(arrow(f"M{RC} {pk_y + pk_h + 28 + r1} V{y2}"))
    b.append(s)
    yb = max(clr_y + hc, y2 + r2) + 34
    b.append(text(w / 2, yb, "The conversation is thrown away. One file carries the state across.", "b", "middle"))
    b.append(legend(yb + 30, [("human", "you type it"), ("helper", "looked up, your work is not changed"), ("n", "Claude or a file"), ("bad", "the session ends")]))
    h = yb + 50
    return diagram(
        h, "Leaving and coming back",
        "In session 1 you work, then run /handoff. It appends a dated note that ends in Next:, and tells you what is uncommitted without "
        "committing anything. The note lands in PROGRESS.md. Then you clear, quit or walk away and the conversation is gone. In a fresh session 2, "
        "/pickup reads the progress file, looks at git for the branch, uncommitted changes and unpushed commits, and at gh for open pull requests and their CI. "
        "It reports where the log and reality disagree and proposes the first step, and builds nothing yet.",
        "\n".join(b) + "\n", w)


# ---- E: what every message re-reads

def jagged(x1, y1, x2, y2, teeth=6):
    """A box whose right edge is ragged: it has no end, it grows."""
    n = teeth
    step = (y2 - y1) / (n * 2)
    pts = [(x1, y1), (x2 - 6, y1)]
    for i in range(1, n * 2):
        pts.append((x2 if i % 2 else x2 - 6, y1 + i * step))
    pts += [(x2 - 6, y2), (x1, y2)]
    return f'<polygon points="{" ".join(f"{px:g},{py:g}" for px, py in pts)}" fill="#1F2125" stroke="{KIND["n"]}"/>'


def fig_reread():
    w, b = W, []
    b.append(lbl(PAD, 38, "What Claude re-reads on every message"))
    by, bh = 52, 86
    segs = [("sys", 28, 170, ["system prompt and", "tool definitions"]), ("md", 202, 160, ["CLAUDE.md"]),
            ("conv", 366, 410, ["the conversation so far:", "every file read, every tool result"]),
            ("new", 780, 132, ["your new", "message"])]
    for key, x, sw, ls in segs:
        if key == "conv":
            b.append(jagged(x, by, x + sw, by + bh))
        else:
            b.append(f'<rect x="{x}" y="{by}" width="{sw}" height="{bh}" rx="6" fill="#1F2125" stroke="{KIND["n"]}"/>')
        for i, l in enumerate(ls):
            ty = by + bh / 2 + 4 - (len(ls) - 1) * 8.5 + i * 17 - (8 if key == "conv" else 0)
            b.append(f'<text x="{x + sw / 2:g}" y="{ty:g}" text-anchor="middle" font-size="12">{esc(l)}</text>')
    b.append(text(366 + 410 - 22, by + bh - 12, "grows with every turn →", "d", "end", size=11))
    # the levers
    ly = by + bh + 34
    lever = lambda cx, y, lines, sw: mbox(cx, y, lines, "helper", size=11, w=sw, pad=6)
    for cx, sw, ls in ((113, 170, ["tool search on: MCP", "tools load on demand"]), (282, 160, ["template asks for", "under 1,500 words"])):
        s, hh = lever(cx, ly, ls, sw)
        b.append(line(f"M{cx} {by + bh} V{ly}"))
        b.append(s)
    cx0, cw0 = 583, 386
    levers = [["scout and analyst read in their own context", "and hand back conclusions"], ["/handoff, a fresh session, /pickup"], ["compaction at 30% of the window"]]
    yy, rail_x = ly, 378
    ys_ = []
    for ls in levers:
        s, hh = lever(cx0, yy, ls, cw0)
        ys_.append(yy + hh / 2)
        b.append(s)
        yy += hh + 8
    b.append(line(f"M{rail_x} {by + bh} V{ys_[-1]:g}"))
    for ym in ys_:
        b.append(arrow(f"M{rail_x} {ym:g} H{cx0 - cw0 / 2:g}"))
    # the cache
    cy0 = yy + 22
    b.append(f'<rect x="28" y="{cy0}" width="884" height="32" rx="6" fill="#1F2125" stroke="{KIND["wait"]}"/>')
    b.append(f'<text x="470" y="{cy0 + 20.5:g}" text-anchor="middle" font-size="12">cache: cheap while warm, full price after 1 hour (subscription) or 5 minutes (API key)</text>')
    s, hh = lever(470, cy0 + 32 + 22, ["idle warning: once the cache has expired, it tells you to run /handoff"], 560)
    b.append(line(f"M470 {cy0 + 32} V{cy0 + 54}"))
    b.append(s)
    h = cy0 + 54 + hh + 52
    b.append(legend(h - 22, [("n", "what is re-sent"), ("helper", "what the kit does about it"), ("wait", "the cache")]))
    return diagram(
        h, "What Claude re-reads on every message",
        "One bar shows what Claude reads again on every message: the system prompt and tool definitions, CLAUDE.md, the conversation so far with every file read "
        "and every tool result, and your new message. The conversation is by far the widest part and grows with every turn. The kit has a lever under each part. "
        "For tool definitions: tool search is on, so MCP tools load on demand. For CLAUDE.md: the template asks for under 1,500 words. For the conversation: scout and "
        "analyst read in their own context and hand back conclusions, handoff then a fresh session then pickup, and compaction at 30 percent of the window. "
        "A thin bar under it shows the cache: cheap while warm, full price after 1 hour on a subscription or 5 minutes with an API key, with the idle warning as the lever.",
        "\n".join(b) + "\n", w)


# ---- F: the session warning ladder

def fig_ladder(K):
    w, b = W, []
    ax, y0, ppk = 96, 74, 0.8  # axis x, y of the top of the scale, pixels per 1k above 100k
    # The scale starts at 100k: below it nothing happens, so the bar does not spend height on it.
    yk = lambda k: y0 + (k - 100) * ppk
    b.append(lbl(PAD, 42, "tokens that every turn re-sends (the scale starts at 100k: below it nothing is shown)"))
    segs = [(100, 150, "#3A3D43"), (150, 200, "#8CC98F"), (200, 250, "#E0B35A"), (250, 300, "#E5786D")]
    for a, c, col in segs:
        b.append(f'<rect x="{ax - 4}" y="{yk(a):g}" width="8" height="{(c - a) * ppk:g}" fill="{col}"/>')
    for k in (100, 150, 200, 250, 300):
        b.append(f'<line x1="{ax + 4}" y1="{yk(k):g}" x2="{ax + 22}" y2="{yk(k):g}" stroke="#6B6F76"/>')
        b.append(text(ax - 12, yk(k) + 4, f"{k}k", "d", "end", size=12))
    b.append(text(ax + 30, yk(100) + 4, "from here an expired cache is worth a warning (below it, too cheap to mention)", "d", size=11))
    for k, s_ in zip((150, 200, 250, 300), K["ladder"]):
        parts = [(s_, "")]
        b.append(runs(ax + 30, yk(k) + 4, parts, 12))
    b.append(f'<line x1="{ax}" y1="{yk(300):g}" x2="{ax}" y2="{yk(300) + 30:g}" stroke="#B99AE0" stroke-dasharray="3 4"/>')
    s, wd = pill(ax + 30, yk(300) + 22, "auto-compaction at 300k with the kit's settings: the last step is seen when compaction is later or off", "#B99AE0", size=11, h=20)
    b.append(s)
    y = yk(300) + 70
    b.append(rule(y - 18))
    cx_, cy_ = 52, y + 22
    b.append(f'<circle cx="{cx_}" cy="{cy_}" r="14" fill="none" stroke="#9A9DA2" stroke-width="1.5"/>'
             f'<path d="M{cx_} {cy_ - 8} V{cy_} L{cx_ + 6} {cy_ + 4}" fill="none" stroke="#9A9DA2" stroke-width="1.5" stroke-linecap="round"/>')
    b.append(text(ax + 30, y + 14, "Once the cache has expired, from 100k tokens up", "b"))
    b.append(runs(ax + 30, y + 38, [(K["idle_free"], "")], 12))
    b.append(runs(ax + 30, y + 60, [("With CC_PRICE_PER_MTOK=18.75 it adds the cost: ", "d"), ("(about $3.85)", "d")], 12))
    h = int(y + 84)
    return diagram(
        h, "The session warnings: size and idle time",
        "A scale of the tokens that every turn re-sends, from 0 to 300k. From 100k up, an expired cache is worth a warning. At 150k the line reads: Context about "
        "152k tokens, re-sent every turn. At 200k: and climbing. At 250k: getting large. At 300k: very large. Each ends: finish this step, run /handoff, then "
        "/pickup in a fresh session. At 300k the kit's settings also compact the conversation by themselves (30% of a 1M window), so the last step is seen when compaction is later or off. Below the scale, once the cache has expired (5 minutes or 1 hour, read from the transcript) "
        "the idle warning says the cache expired and how many tokens are re-sent.",
        "\n".join(b) + "\n", w)


# ---- H: when Fable is not on your account

def fig_fable():
    w, cx, b = 740, 300, []
    b.append(box(cx, 24, "expert-reviewer asks for Fable", "human"))
    b.append(arrow(f"M{cx} 58 V82"))
    b.append(diamond(cx, 112, "Fable allowed?", 100, 30))
    lf = 450
    sv, _ = mbox(lf + 130, 96, ["reviews, first line:", "Ran on Fable"], "review", w=260)
    b.append(arrow(f"M{cx + 100} 112 H{lf}"))
    b.append(sv)
    b.append(lbl(cx + 108, 105, "yes"))
    b.append(arrow(f"M{cx} 142 V178"))
    b.append(lbl(cx + 8, 165, "no"))
    b.append(lbl(cx - 210, 198, "It runs on another model, with no error, in this order:"))
    items = ["1. newest allowed model of the same family", "2. CLAUDE_CODE_SUBAGENT_MODEL (the kit sets Haiku)", "3. model of the main session"]
    yy = 214
    for i, s_ in enumerate(items):
        b.append(box(cx, yy, s_, "n", w=400, size=12))
        if i < 2:
            b.append(arrow(f"M{cx} {yy + 34} V{yy + 52}", True))
        yy += 52
    b.append(f'<rect x="{cx - 220}" y="178" width="440" height="{yy - 178 - 4}" rx="8" fill="none" stroke="#3A3D43" stroke-dasharray="4 4"/>')
    d2 = yy + 54
    b.append(arrow(f"M{cx} {yy - 4} V{d2 - 30}"))
    b.append(diamond(cx, d2, "Is it Fable or Opus?", 110, 30))
    sv, _ = mbox(lf + 130, d2 - 16, ["reviews, first line", "names the model"], "review", w=260)
    b.append(arrow(f"M{cx + 110} {d2} H{lf}"))
    b.append(sv)
    b.append(lbl(cx + 120, d2 - 7, "yes"))
    b.append(arrow(f"M{cx} {d2 + 30} V{d2 + 62}"))
    b.append(lbl(cx + 8, d2 + 50, "no"))
    b.append(box(cx, d2 + 62, "stops: EXPERT-REVIEWER ABORTED", "bad", size=12))
    b.append(arrow(f"M{cx} {d2 + 96} V{d2 + 124}"))
    b.append(box(cx, d2 + 124, "Claude starts it again on Opus at xhigh", "human", size=12))
    ny = d2 + 124 + 34 + 28
    s, nh = mbox(w / 2, ny, ["No Fable for good? Set model: opus and effort: xhigh in", "your copy of the agent, and the first start is not wasted."], "n", w=520)
    b.append(s.replace(f'stroke="{KIND["n"]}"', f'stroke="{KIND["n"]}" stroke-dasharray="4 4"', 1))
    h = ny + nh + 54
    b.append(legend(h - 24, [("human", "Claude Code or you"), ("wait", "decision"), ("review", "a review happens"), ("bad", "it stops")]))
    return diagram(
        h, "What happens when expert-reviewer cannot get Fable",
        "expert-reviewer asks for Fable. If Fable is allowed, it reviews and the first line of the report says it ran on Fable. If not, Claude Code runs it on another "
        "model without an error, trying in order: the newest allowed model of the same family, then the model in CLAUDE_CODE_SUBAGENT_MODEL, which the kit sets to Haiku, "
        "then the model of the main session. If that model is Fable or Opus, the agent reviews and names the model in its first line. If not, it stops with "
        "EXPERT-REVIEWER ABORTED and Claude starts it again on Opus at xhigh effort. If you never have Fable, set model: opus and effort: xhigh in your copy of the agent.",
        "\n".join(b) + "\n", w)


# ---- I: a label only counts after the last push

def fig_timeline(G):
    w, b = W, []

    def gate_label(sc):
        j = json.loads(sc["out"][0])
        st = (j.get("approval") or {}).get("state") if isinstance(j.get("approval"), dict) else None
        return j["verdict"] if j["verdict"] == "GREEN" else f"{j['verdict']}, {st}", ("review" if j["verdict"] == "GREEN" else "bad")

    green, gk = gate_label(G["approved"])
    stale, sk = gate_label(G["stale"])
    cols = [110, 290, 470, 650, 830]
    rows = [("The label is added after the push", 40, [(1, "push 4f2a9c1", "human"), (2, "label approved", "wait"), (3, "gate: " + green, gk)]),
            ("The label is older than the last push", 196, [(0, "label approved", "wait"), (1, "push 9b1e0c7", "human"), (2, "gate: " + stale, sk),
                                                              (3, "remove the label, add it again", "wait"), (4, "gate: " + green, gk)])]
    for title, ty, nodes in rows:
        ay = ty + 52
        b.append(text(PAD, ty, title, "b"))
        b.append(arrow(f"M{PAD} {ay} H{W - PAD}"))
        b.append(lbl(W - PAD, ay - 10, "time", "end"))
        for ci, lab, kind in nodes:
            x = cols[ci]
            b.append(f'<circle cx="{x}" cy="{ay}" r="8" fill="#17181A" stroke="{KIND[kind]}" stroke-width="2"/>')
            for k, ln in enumerate(wrap(lab, 22)):
                b.append(f'<text x="{x}" y="{ay + 30 + k * 16}" text-anchor="middle" font-size="12">{esc(ln)}</text>')
    b.append(lbl(PAD, 336, "A label that is already on the PR stays stale: adding it again is no new event. Take it off, then put it on again."))
    b.append(legend(372, [("human", "a push"), ("wait", "the label"), ("review", "gate: GREEN"), ("bad", "gate: NOT_APPROVED")]))
    return diagram(
        396, "A label only counts after the last push",
        "Two timelines. In the first, a push of 4f2a9c1 comes first, then the label approved, and the gate says GREEN. In the second, the label approved comes first, then "
        "a push of 9b1e0c7, and the gate says NOT_APPROVED, stale. Then you remove the label and add it again, and the gate says GREEN.",
        "\n".join(b) + "\n", w)


# ---- the list of figures

def build(L, C, K, G):
    return {
        "docs/assets/session.svg": fig_session(L),
        "docs/assets/statusline.svg": fig_statusline(L),
        "docs/assets/daily-flow.svg": fig_daily_flow(),
        "docs/assets/run-kit-review.svg": fig_run_sequence(),
        "docs/assets/adr-lifecycle.svg": fig_adr(),
        "kit/personas/process.svg": fig_personas(),
        "docs/assets/what-lands-where.svg": fig_tree(C),
        "docs/assets/statusline-annotated.svg": fig_statusline_notes(L),
        "docs/assets/gate-verdicts.svg": fig_gate(G),
        "docs/assets/leaving-and-coming-back.svg": fig_handoff(),
        "docs/assets/what-claude-rereads.svg": fig_reread(),
        "docs/assets/session-warnings.svg": fig_ladder(K),
        "docs/assets/install-output.svg": fig_install(C),
        "docs/assets/update-output.svg": fig_update(C),
        "docs/assets/fable-fallback.svg": fig_fable(),
        "docs/assets/label-timeline.svg": fig_timeline(G),
    }


def main():
    check = "--check" in sys.argv[1:]
    for tool in ("bash", "git", "jq"):
        need(tool)
    sb = Sandbox()
    try:
        L = render_status_lines(sb)
    finally:
        sb.close()
    files = build(L, cap_install(), cap_hooks(), cap_gate())
    if check:
        bad = [f"{n} is out of date, run: python3 docs/assets/make-figures.py" for n, c in files.items()
               if not (ROOT / n).is_file() or (ROOT / n).read_bytes() != c.encode("utf-8")]
        known = set(files)
        for d in ("docs/assets", "kit/personas"):
            for p in sorted((ROOT / d).glob("*.svg")):
                rel = str(p.relative_to(ROOT))
                if rel not in known:
                    bad.append(f"{rel} is not made by this script: add it here, or delete it")
        for m in bad:
            print(m)
        sys.exit(1 if bad else 0)
    for n, c in files.items():
        (ROOT / n).write_bytes(c.encode("utf-8"))
        print(f"wrote {n}")


if __name__ == "__main__":
    main()
