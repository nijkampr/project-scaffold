#!/usr/bin/env python3
"""Regenerates the figures: docs/assets/session.svg and statusline.svg, the three diagrams in docs/assets
(daily-flow.svg, run-kit-review.svg, adr-lifecycle.svg) and kit/personas/process.svg.

Usage: python3 docs/assets/make-figures.py [--check]

The diagrams are laid out by hand in this file. The status line in the session and statusline figures is the real output of kit/lib/statusline-command.sh,
run on fixed input in a throwaway folder (fake HOME, a git repository named my-app).
Without a flag the files are written where they live in the repo. With --check nothing is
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
    return {"docs/assets/session.svg": inline(ses), "docs/assets/statusline.svg": inline(stl),
            "docs/assets/daily-flow.svg": inline(daily_flow()),
            "docs/assets/run-kit-review.svg": inline(run_sequence()),
            "docs/assets/adr-lifecycle.svg": inline(adr_lifecycle()),
            "kit/personas/process.svg": inline(personas_flow())}


# ---- Diagram figures (hand-laid-out; the text is the diagram it replaces, nothing is measured from the repo)

CW = 7.85  # width of one character of the figure font at FS
HALO = 'stroke="#17181A" stroke-width="4" paint-order="stroke"'
KIND = {  # stroke colour per kind of box
    "n": "#3A3D43", "human": "#38A7DA", "helper": "#6FC3C9", "review": "#8CC98F",
    "wait": "#E0B35A", "bad": "#E5786D", "old": "#B99AE0",
}


def bw(label, pad=28):
    return int(len(label) * CW + pad)


def box(cx, y, label, kind="n", h=34, w=None):
    w = w or bw(label)
    x = cx - w / 2
    return (f'<rect x="{x:g}" y="{y}" width="{w}" height="{h}" rx="6" fill="#1F2125" stroke="{KIND[kind]}"/>'
            f'<text x="{cx:g}" y="{y + h / 2 + 4.5:g}" text-anchor="middle">{esc(label)}</text>')


def diamond(cx, cy, label, hw, hh):
    pts = f"{cx - hw:g},{cy} {cx:g},{cy - hh} {cx + hw:g},{cy} {cx:g},{cy + hh}"
    return (f'<polygon points="{pts}" fill="#1F2125" stroke="{KIND["wait"]}"/>'
            f'<text x="{cx:g}" y="{cy + 4.5:g}" text-anchor="middle">{esc(label)}</text>')


def arrow(d, dash=False):
    da = ' stroke-dasharray="5 4"' if dash else ""
    return f'<path d="{d}" fill="none" stroke="#9A9DA2" stroke-width="1.5"{da} marker-end="url(#ah)"/>'


def lbl(x, y, s, anchor="start", halo=False):
    h = f" {HALO}" if halo else ""
    return f'<text x="{x:g}" y="{y:g}" text-anchor="{anchor}" fill="#9A9DA2" font-size="{FS - 1}"{h}>{esc(s)}</text>'


DEFS = ('<defs><marker id="ah" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto">'
        '<path d="M0 0L10 5L0 10z" fill="#9A9DA2"/></marker></defs>')


def diagram(h, title, desc, body, style=""):
    st = f"\n  <style>\n{style}  </style>" if style else ""
    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {h}" width="{W}" height="{h}" {ROOT_ATTRS} role="img" aria-labelledby="t d">
  <title id="t">{esc(title)}</title>
  <desc id="d">{esc(desc)}</desc>{st}
  {DEFS}
  {card(h)}
{body}</svg>
"""


def daily_flow():
    cx, g, b = 470, 24, []
    ys = {}
    y = 28
    for k in "AB":
        ys[k] = y
        y += 34 + g
    dy = y + 36          # centre of the diamond
    y = dy + 36 + g
    ys["D"] = ys["E"] = y
    y += 34 + 32
    for k in "FGHI":
        ys[k] = y
        y += 34 + g
    h = y - g + 28
    t = {"A": "You describe the task", "B": "Coordinator plans and decides",
         "D": "scout or analyst reads and returns conclusions", "E": "Coordinator looks it up itself",
         "F": "Coordinator builds with tests first", "G": "One review at the end, one to three personas",
         "H": "Fix, push, open the PR", "I": "Progress log updated"}
    kinds = {"A": "human", "D": "helper", "G": "review"}
    dcx, ecx = 250, 690
    for k in "ABFGHI":
        b.append(box(cx, ys[k], t[k], kinds.get(k, "n")))
    b.append(box(dcx, ys["D"], t["D"], "helper"))
    b.append(box(ecx, ys["E"], t["E"]))
    b.append(diamond(cx, dy, "Is there a lot to read?", 150, 36))
    b.append(arrow(f"M{cx} {ys['A'] + 34} V{ys['B']}"))
    b.append(arrow(f"M{cx} {ys['B'] + 34} V{dy - 36}"))
    b.append(arrow(f"M{cx - 150} {dy} H{dcx} V{ys['D']}"))
    b.append(arrow(f"M{cx + 150} {dy} H{ecx} V{ys['E']}"))
    b.append(lbl(cx - 160, dy - 8, "yes", "end"))
    b.append(lbl(cx + 160, dy - 8, "no"))
    jy = ys["D"] + 34 + 16
    b.append(arrow(f"M{dcx} {ys['D'] + 34} V{jy} H{cx} V{ys['F']}"))
    b.append(f'<path d="M{ecx} {ys["E"] + 34} V{jy} H{cx}" fill="none" stroke="#9A9DA2" stroke-width="1.5"/>')
    for a, c in ("FG", "GH", "HI"):
        b.append(arrow(f"M{cx} {ys[a] + 34} V{ys[c]}"))
    return diagram(
        h, "A normal working day with the kit",
        "You describe the task. The coordinator plans and decides. If there is a lot to read, scout or analyst reads and returns "
        "conclusions. If not, the coordinator looks it up itself. Either way the coordinator then builds with tests first, "
        "asks for one review at the end by one to three personas, fixes, pushes and opens the PR, and updates the progress log.",
        "\n".join(b) + "\n")


def personas_flow():
    cx, g, b = 300, 24, []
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
    h = y + 34 + 28
    for k, s, kind in steps:
        b.append(box(cx, ys[k], s, kind))
    b.append(diamond(cx, dy, "prototype: yes?", 110, 36))
    b.append(box(cx, ys["H"], "Build, slice by slice"))
    gcx = 700
    b.append(box(gcx, ys["G"], "UX designer: design brief and prototype"))
    b.append(box(cx, ys["I"], "Review of the finished change", "review"))
    b.append(box(cx, ys["J"], "Sign-off against the acceptance criteria", "review"))
    for a, c in zip("ABCD", "BCDE"):
        b.append(arrow(f"M{cx} {ys[a] + 34} V{ys[c]}"))
    b.append(arrow(f"M{cx} {ys['E'] + 34} V{dy - 36}"))
    b.append(arrow(f"M{cx} {dy + 36} V{ys['H']}"))
    b.append(lbl(cx + 10, dy + 36 + 17, "no"))
    b.append(arrow(f"M{cx + 110} {dy} H{gcx} V{ys['G']}"))
    b.append(lbl(cx + 120, dy - 8, "yes"))
    b.append(arrow(f"M{gcx - bw('UX designer: design brief and prototype') // 2} {ys['G'] + 17} H{cx + bw('Build, slice by slice') // 2}"))
    b.append(arrow(f"M{cx} {ys['H'] + 34} V{ys['I']}"))
    b.append(arrow(f"M{cx} {ys['I'] + 34} V{ys['J']}"))
    return diagram(
        h, "How the review personas fit the process",
        "A human writes the brief. The product lead turns it into a PRD and tickets, and a review of requirements follows. The architect "
        "writes the slice plan, and a review of the plan follows. If the brief says prototype: yes, the UX designer writes a design brief "
        "and a prototype before the build; if not, the build starts at once. Builders build slice by slice, the finished change is reviewed, "
        "and sign-off checks it against the acceptance criteria.",
        "\n".join(b) + "\n")


def adr_lifecycle():
    cx, b = 470, []
    b.append(f'<circle cx="{cx}" cy="34" r="6" fill="#E8E9EA"/>')
    b.append(arrow(f"M{cx} 40 V90"))
    b.append(lbl(cx + 12, 70, "Claude or a person writes it"))
    b.append(box(cx, 90, "Proposed", "wait", w=bw("Proposed", 40)))
    lx, rx = 290, 650
    b.append(arrow(f"M{cx - 30} 124 V152 H{lx} V196"))
    b.append(arrow(f"M{cx + 30} 124 V152 H{rx} V196"))
    b.append(lbl((lx + cx - 30) / 2, 144, "a human accepts", "middle"))
    b.append(lbl((rx + cx + 30) / 2, 144, "a human rejects", "middle"))
    b.append(box(lx, 200, "Accepted", "review", w=bw("Accepted", 40)))
    b.append(box(rx, 200, "Rejected", "bad", w=bw("Rejected", 40)))
    b.append(arrow(f"M{lx} 234 V290"))
    b.append(lbl(lx + 12, 268, "a newer ADR replaces it"))
    b.append(box(lx, 294, "Superseded", "old", w=bw("Superseded", 40)))
    return diagram(
        344, "The life of a decision record",
        "A decision record starts when Claude or a person writes it, with the status Proposed. A human accepts it, which makes it "
        "Accepted, or rejects it, which makes it Rejected. An accepted record becomes Superseded when a newer ADR replaces it.",
        "\n".join(b) + "\n")


def run_sequence():
    names = ["You", "Coordinator", "Implementer", "CI", "Reviewer"]
    X = {"You": 90, "Coordinator": 300, "Implementer": 520, "CI": 710, "Reviewer": 850}
    top, step = 16, 38
    steps = []        # one entry per animation step, in order
    y = [88]

    def msg(a, c, text, dash=False):
        x1, x2 = X[a], X[c]
        s = 6 if x2 > x1 else -6
        steps.append(arrow(f"M{x1 + s} {y[0]} H{x2 - s}", dash) + lbl((x1 + x2) / 2, y[0] - 7, text, "middle", True))
        y[0] += step

    msg("You", "Coordinator", "Read the handoff and execute it")
    msg("Coordinator", "Implementer", "Ticket, worktree, builder rules")
    msg("Implementer", "CI", "Push and open the PR")
    msg("Implementer", "Coordinator", "PR number and head SHA", True)
    msg("Coordinator", "CI", "ci-green.sh in the background")
    msg("CI", "Coordinator", "RESULT GREEN on that head", True)
    msg("Coordinator", "Reviewer", "Fresh reviewer, diff, personas")
    msg("Reviewer", "Coordinator", "Verdict per persona", True)
    ftop = y[0] - step + 20
    fx1, fx2 = X["Coordinator"] - 50, X["Reviewer"] + 50
    ny = ftop + 50 + step + 16
    fbot = ny + 28 + 12
    steps.append(f'<rect x="{fx1}" y="{ftop}" width="{fx2 - fx1}" height="{fbot - ftop}" rx="4" fill="none" stroke="#3A3D43"/>'
                 f'<rect x="{fx1}" y="{ftop}" width="40" height="20" rx="4" fill="#1F2125" stroke="#3A3D43"/>'
                 f'<text x="{fx1 + 20}" y="{ftop + 14.5}" text-anchor="middle" fill="#E0B35A">alt</text>'
                 f'<text x="{fx1 + 52}" y="{ftop + 14.5}" fill="#9A9DA2" font-size="{FS - 1}">A finding blocks</text>')
    y[0] = ftop + 50
    msg("Coordinator", "Implementer", "Fix it")
    msg("Implementer", "CI", "Push")
    nx, nw = X["Coordinator"] - 15, X["Reviewer"] - X["Coordinator"] + 30
    steps.append(f'<rect x="{nx}" y="{ny}" width="{nw}" height="28" rx="4" fill="#26241C" stroke="#E0B35A"/>'
                 f'<text x="{nx + nw / 2:g}" y="{ny + 18.5}" text-anchor="middle">CI again, then a new reviewer</text>')
    y[0] = fbot + 36
    msg("Coordinator", "CI", "gate.sh pr sha")
    msg("CI", "Coordinator", "Exit 0, still the same head", True)
    msg("Coordinator", "You", "Merge, or merges itself if allowed")
    h = y[0] - step + 30
    life = "".join(f'<line x1="{X[p]}" y1="{top + 32}" x2="{X[p]}" y2="{h - 14}" stroke="#3A3D43" stroke-dasharray="3 5"/>' for p in names)
    heads = "".join(box(X[p], top, p, "human" if p == "You" else "n", h=32, w=bw(p, 36)) for p in names)
    body = life + "\n" + heads + "\n" + "\n".join(f'<g class="a a{i + 1}">{s}</g>' for i, s in enumerate(steps)) + "\n"
    css = "".join(f"      .a{i + 1} {{ animation: show 0.5s ease-out {0.4 + i * 0.7:.1f}s both; }}\n" for i in range(len(steps)))
    style = ("    @media (prefers-reduced-motion: no-preference) {\n"
             "      @keyframes show { from { opacity: 0; } to { opacity: 1; } }\n" + css + "    }\n")
    return diagram(
        h, "Builder, reviewer, CI and gate on one pull request",
        "You tell the coordinator to read the handoff and execute it. The coordinator sends the implementer a ticket, a worktree and "
        "the builder rules. The implementer pushes and opens the PR and returns the PR number and head SHA. The coordinator runs "
        "ci-green.sh in the background and CI answers RESULT GREEN on that head. The coordinator starts a fresh reviewer with the diff "
        "and the personas, and gets a verdict per persona. If a finding blocks, the implementer fixes it and pushes, CI runs again "
        "and a new reviewer looks. Then the coordinator runs gate.sh with the PR and the SHA, CI answers exit 0 with the same head, "
        "and the coordinator hands the merge to you, or merges itself if allowed.",
        body, style)


def main():
    check = "--check" in sys.argv[1:]
    for tool in ("bash", "git", "jq"):
        need(tool)
    files = build(render_status_lines())
    if check:
        bad = [n for n, c in files.items()
               if not (ROOT / n).is_file() or (ROOT / n).read_bytes() != c.encode("utf-8")]
        for n in bad:
            print(f"{n} is out of date, run: python3 docs/assets/make-figures.py")
        sys.exit(1 if bad else 0)
    for n, c in files.items():
        (ROOT / n).write_bytes(c.encode("utf-8"))
        print(f"wrote {n}")


if __name__ == "__main__":
    main()
