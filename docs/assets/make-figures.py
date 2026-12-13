#!/usr/bin/env python3
"""Regenerates docs/assets/session.svg and docs/assets/statusline.svg.

Usage: python3 docs/assets/make-figures.py [--check]

The status line in the figures is the real output of kit/lib/statusline-command.sh,
run on fixed input in a throwaway folder (fake HOME, a git repository named my-app).
Without a flag the two files are written next to this script. With --check nothing is
written: the script compares what it would write with the committed files, names each
file that differs and exits 1. Needs python3 (standard library only), bash, git and jq.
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

ROWS = [
    ("scout", "haiku", "reads 14 files, hands back 9 lines with file:line"),
    ("implementer", "sonnet", "own worktree, tests first, opens PR #12"),
    ("reviewer", "sonnet", 'fresh context, while CI runs, as meticulous-qa and security-reviewer: <tspan class="g">pass</tspan>, <tspan class="g">pass</tspan>'),
    ("ci-green.sh", "script", 'waits for CI: <tspan class="g">GREEN</tspan> on <tspan class="d">4f2a9c1</tspan>'),
    ("gate.sh", "script", '<tspan class="g">GREEN</tspan>, and the head is still the <tspan class="d">4f2a9c1</tspan> the reviewer saw'),
    ("main session", "opus", "merges PR #12, updates the progress log"),
]


def esc(s):
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


# Colours and weights go in as attributes, not as CSS, so the figures also look right in
# viewers that ignore a <style> block. CSS is used for the animation only.
FS = 13
ROOT_ATTRS = f'font-family="{FONT}" font-size="{FS}" fill="#E8E9EA"'
STYLE = {
    "d": 'fill="#9A9DA2"', "b": 'font-weight="600"',
    "g": 'fill="#8CC98F"', "y": 'fill="#E0B35A"', "r": 'fill="#E5786D"',
    "c": 'fill="#6FC3C9"', "m": 'fill="#B99AE0"', "u": 'fill="#38A7DA"',
    "k": 'fill="#38A7DA"', "lbl": f'fill="#9A9DA2" font-size="{FS - 1}"',
}


def inline(svg):
    """Turns class="g b" into attributes. The animation classes (a a0, a a1, ...) stay."""
    def rep(m):
        names = m.group(1).split()
        return m.group(0) if names[0] == "a" else " ".join(STYLE[n] for n in names)
    return re.sub(r'class="([a-z0-9 ]+)"', rep, svg)


def card(h):
    return f'<rect x="0.5" y="0.5" width="{W - 1}" height="{h - 1}" rx="10" fill="#17181A" stroke="#2C2E33"/>'


def text(x, y, inner, cls=None):
    c = f' class="{cls}"' if cls else ""
    return f'<text x="{x}" y="{y}"{c} xml:space="preserve">{inner}</text>'


def ansi(line):
    """ANSI colour codes to tspans."""
    out, bold, dim, col = "", False, False, ""
    for p in re.split(r"(\x1b\[[0-9;]*m)", line):
        if not p:
            continue
        m = re.fullmatch(r"\x1b\[([0-9;]*)m", p)
        if m:
            for c in [int(x or 0) for x in (m.group(1) or "0").split(";")]:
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
        cls = " ".join(x for x in [col or ("d" if dim else ""), "b" if bold else ""] if x)
        out += f'<tspan class="{cls}">{esc(p)}</tspan>' if cls else esc(p)
    return out


def need(tool):
    if shutil.which(tool) is None:
        sys.exit(f"make-figures.py: {tool} is required and was not found on PATH")


def render_status_lines():
    """Runs the status line on the four inputs and returns {name: [line, ...]}."""
    tmp = Path(tempfile.mkdtemp(prefix="make-figures."))
    try:
        home = tmp / "home"
        app = tmp / "my-app"
        (home / ".claude" / "lib").mkdir(parents=True)
        app.mkdir()
        genv = {
            "PATH": os.environ.get("PATH", ""),
            "HOME": str(home),
            "GIT_CONFIG_GLOBAL": "/dev/null",
            "GIT_CONFIG_NOSYSTEM": "1",
        }
        ident = ["-c", "user.name=Figures", "-c", "user.email=figures@example.invalid"]

        def git(*args):
            subprocess.run(["git", *ident, *args], cwd=app, env=genv, check=True,
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

        git("init", "-q", "-b", "feat/search")
        (app / "README.md").write_text("my-app\n")
        git("add", "README.md")
        git("commit", "-q", "-m", "init")
        (app / "notes.txt").write_text("untracked\n")

        now = int(time.time())
        # Offsets keep half a minute of margin so the rendered minutes do not flip between runs.
        rl = {
            "five_hour": {"used_percentage": 31, "resets_at": now + 2 * 3600 + 13 * 60 + 30},
            "seven_day": {"used_percentage": 12, "resets_at": now + 2 * 86400 + 23 * 3600 + 30 * 60},
        }
        base = {
            "model": {"display_name": "Opus 5.5"},
            "effort": {"level": "medium"},
            "workspace": {"current_dir": str(app)},
            "cwd": str(app),
            "session_id": "s1",
            "cost": {"total_cost_usd": 4.82, "total_lines_added": 212, "total_lines_removed": 38},
            "context_window": {"used_percentage": 8, "context_window_size": 1000000},
            "pr": {"number": 12, "review_state": "approved"},
        }
        fixtures = {
            "hero": {**base,
                     "cost": {**base["cost"], "total_duration_ms": 47 * 60000},
                     "prompt_cache": {"warm": True, "hit_ratio": 0.94, "expires_at": now + 51 * 60 + 30},
                     "rate_limits": rl},
            "sub": {**base, "rate_limits": rl},
            "gateway": {**base, "rate_limits": {"spend_limit": {
                "used_percentage": 62, "used_usd": 31, "limit_usd": 50, "period": "monthly"}}},
            "payg": {**base},
        }
        env = {k: v for k, v in os.environ.items()
               if k not in ("CC_MONTH_BUDGET", "CC_STATUS_USAGE", "CC_STATUS_KUBE",
                            "CC_STATUS_GIT", "CC_TOP_MODELS")}
        env.update(genv)
        cost = home / ".claude" / "lib" / "statusline-cost.sh"
        lines = {}
        for name, data in fixtures.items():
            if cost.exists():
                cost.unlink()
            if name == "payg":
                cost.write_text('echo "0 8.5 2 3.25 60 82 +40 120.5"\n')
            r = subprocess.run(["bash", str(SCRIPT)], cwd=app, env=env, input=json.dumps(data),
                               capture_output=True, text=True)
            lines[name] = (r.stdout + r.stderr).split("\n")
        return lines
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def build(L):
    svg = {k: [ansi(x) for x in v] for k, v in L.items()}

    # session.svg
    y, body, kf = 44, "", ""
    body += f'<g class="a a0">{text(PAD, y, f"""<tspan class="k b">&gt;</tspan> Add search to the orders page. One review at the end, merge on green.""")}</g>\n'
    y += 34
    for i, (name, model, what) in enumerate(ROWS):
        body += (f'<g class="a a{i + 1}">{text(PAD, y, f"""<tspan class="b">{name}</tspan>""")}'
                 f'{text(PAD + 132, y, model, "d")}{text(PAD + 200, y, what)}</g>\n')
        y += 24
    y += 6
    body += f'<line x1="{PAD}" y1="{y - 10}" x2="{W - PAD}" y2="{y - 10}" stroke="#2C2E33"/>\n'
    y += 14
    body += text(PAD, y, svg["hero"][0]) + "\n"
    y += 22
    body += text(PAD, y, svg["hero"][1]) + "\n"
    hs = y + 26
    for i in range(len(ROWS) + 1):
        start = 0.4 if i == 0 else 1.6 + (i - 1) * 1.6
        a = f"{start / 22 * 100:.2f}"
        b = f"{(start + 0.5) / 22 * 100:.2f}"
        kf += (f"      @keyframes a{i} {{ 0%, {a}% {{ opacity: 0; }} {b}%, 95% {{ opacity: 1; }} 100% {{ opacity: 0; }} }}\n"
               f"      .a{i} {{ animation: a{i} 22s linear infinite; }}\n")
    ses = f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {hs}" width="{W}" height="{hs}" {ROOT_ATTRS} role="img" aria-labelledby="t d">
  <title id="t">A Claude Code session with the scaffold</title>
  <desc id="d">The main session gets one request. scout reads 14 files on a cheap model and hands back 9 lines. implementer builds in its own worktree and opens a pull request. A fresh reviewer reviews as two personas while CI runs. ci-green.sh waits for CI. gate.sh confirms CI is green on the commit the reviewer saw. The main session merges. Its status line shows the context at 8 percent.</desc>
  <style>
    @media (prefers-reduced-motion: no-preference) {{
{kf}    }}
  </style>
  {card(hs)}
{body}</svg>
"""

    # statusline.svg
    y2, b2 = 40, ""
    b2 += text(PAD, y2, svg["sub"][0]) + "\n"
    y2 += 20
    b2 += text(PAD, y2, "Line 1 is the same for everyone: model, effort, folder, branch, pull request, changed lines, session time.", "lbl") + "\n"
    y2 += 22
    for lbl, key in [
        ("Pro or Max: how much of the 5-hour and weekly limit is used", "sub"),
        ("Behind a Claude apps gateway: how much of the spend limit is used", "gateway"),
        ("API key or pay per use: dollars for this session, and with ccusage also today", "payg"),
    ]:
        b2 += f'<line x1="{PAD}" y1="{y2 - 4}" x2="{W - PAD}" y2="{y2 - 4}" stroke="#2C2E33"/>\n'
        y2 += 20
        b2 += text(PAD, y2, lbl, "lbl") + "\n"
        y2 += 22
        b2 += text(PAD, y2, svg[key][1]) + "\n"
        y2 += 24
    hl = y2 - 2
    stl = f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {hl}" width="{W}" height="{hl}" {ROOT_ATTRS} role="img" aria-labelledby="t d">
  <title id="t">The status line for three ways of paying</title>
  <desc id="d">Line 1 shows model, effort, folder, branch, pull request, changed lines and session time. Line 2 shows the context size and then usage: on Pro or Max the 5-hour and weekly limits, behind a Claude apps gateway the spend limit, and with an API key or pay per use the dollars for the session and, with ccusage, for today.</desc>
  {card(hl)}
{b2}</svg>
"""
    return {"session.svg": inline(ses), "statusline.svg": inline(stl)}


def main():
    check = "--check" in sys.argv[1:]
    for tool in ("bash", "git", "jq"):
        need(tool)
    files = build(render_status_lines())
    if check:
        bad = [n for n, c in files.items()
               if not (HERE / n).is_file() or (HERE / n).read_bytes() != c.encode("utf-8")]
        for n in bad:
            print(f"docs/assets/{n} is out of date, run: python3 docs/assets/make-figures.py")
        sys.exit(1 if bad else 0)
    for n, c in files.items():
        (HERE / n).write_bytes(c.encode("utf-8"))
        print(f"wrote docs/assets/{n}")


if __name__ == "__main__":
    main()
