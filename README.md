<p align="center">
  <img src="docs/assets/session.svg" width="940" alt="A Claude Code session with the scaffold. The main session gets one request. scout reads 14 files and hands back 9 lines, implementer builds in its own worktree and opens a pull request, a fresh reviewer passes it as two personas while CI runs, ci-green.sh waits for CI, gate.sh confirms green on the commit the reviewer saw, and the main session merges with its context at 8%.">
</p>

# Project scaffold for Claude Code

A ready-made way of working with [Claude Code](https://code.claude.com/docs/en/overview), Anthropic's coding assistant in the terminal. Install it once and every repository gets the same setup: a main session that plans and decides, helper agents on cheaper models for the reading, the building and the review, and scripts that decide whether CI is green.

**Here's the reality:** Claude re-reads the whole conversation on every message. On a long session that re-reading is most of the bill, or most of your limit on Pro and Max. This kit keeps the main session small. Big reading goes to a helper that hands back a summary, and what has to survive a long build goes into a progress log instead of the conversation.

It comes out of a setup that is in daily use, and it follows Anthropic's [harness guidance](https://claude.dev/blog/unhobbling-agent-harnesses/): short instructions, one review at the end, and rules in code instead of capital letters in a prompt.

## What you get

| | |
|---|---|
| **Six helper agents** | `scout` reads, `analyst` judges, `implementer` builds and `reviewer` reviews. `expert-reviewer` and `finding-verifier` are for the places where a mistake is expensive. Each has its own model and a limited list of tools. |
| **Two skills** | `handoff` and `pickup`. One leaves the repo resumable before you clear or quit, the other starts the next session from the progress log and what git and GitHub say. |
| **An output style** | `Direct`: answer first, no preamble or praise, no recap, numbers next to claims. Installed but off. You switch it on with `/config`, see the [reference](docs/reference.md#the-output-style). |
| **Two warnings** | One when the conversation gets large or you come back to it after a long break. One after a streak of heavy reading in the main session, or when a helper would run on an expensive model. |
| **A status line** | Model, branch, pull request, context size and your usage, counted the way your plan counts it. |
| **Twelve personas** | Written reviewer and planner roles (QA, security, on-call, architect and more) for the one review at the end. |
| **Decisions and docs** | Optional: an ADR (architecture decision record) folder with an index, a brief template and a check that keeps the index honest. The personas and the handoff file cite these. |
| **Per-project files** | A short `CLAUDE.md` template and a progress log. For long builds also a handoff file, builder rules and two CI scripts with tests behind them. |

## Quick start

You need Claude Code, git, jq and bash. The run kit also needs the GitHub CLI (`gh`), logged in with `gh auth login`. The bash 3.2 that macOS ships is fine. It works on macOS and Linux; on Windows, use WSL. The scripts check for what is missing and tell you before they change anything.

**1. Install, once per machine**

```bash
git clone https://github.com/nijkampr/project-scaffold.git ~/project-scaffold
bash ~/project-scaffold/install.sh
```

Agents, skills, warnings and the status line go to `~/.claude/`. A file you already have is never overwritten. An existing `settings.json` is left alone too: the kit's settings are saved next to it, with a prompt that lets Claude merge the two. Start a new Claude Code session afterwards.

**2. Add it to a repository**

```bash
bash ~/project-scaffold/new-project.sh ~/code/my-app
```

| Size | Command | Adds | Use it for |
|---|---|---|---|
| **Just build** | `new-project.sh <repo>` | `CLAUDE.md`, `.claude/PROGRESS.md` | Almost everything: build, fix, push, open a PR. |
| **Reviewers** | `new-project.sh --personas <repo>` | `docs/personas/` | Structured reviews at the end. |
| **Decisions** | `new-project.sh --docs <repo>` | `docs/adr/`, `docs/brief-template.md`, `.claude/check-adrs.sh`, on top of the default | Repos where decisions must bind and stay written down. |
| **Golden cases** | `new-project.sh --golden <repo>` | `.claude/golden/` with a runner and one example case, on top of the default | Checking after a change to `CLAUDE.md` or an agent, or a new Claude Code version, that Claude still does what the repo needs. Spends real tokens, so it asks first. `--run` does not add it. |
| **Run kit** | `new-project.sh --run <repo>` | All of the above, including the `--docs` files, plus `.claude/handoff.md`, `builder-rules.md`, `ci-green.sh` and `gate.sh` | Long builds with many PRs and several agents building in parallel. |

Start small. You can run it again with another flag later: existing files are skipped.

**3. Let Claude fill in `CLAUDE.md`**

Open Claude Code in the repo and say:

> Fill in CLAUDE.md from what you see in this repo. Keep it under 1,500 words. Ask me for the boundaries.

**4. Check it**

`ls ~/.claude/agents` lists the six agents, and the status line shows up under the prompt after Claude's first answer. If you already had a `settings.json`, it shows up once you have merged the kit's settings.

[Install](docs/install.md) has the details: what the installer skips, how the settings merge works, and what happens in a repo that already has a `CLAUDE.md`.

## How you work with it

**Normal work.** Talk to Claude in the repo. It looks up small things itself and hands big reading to `scout` or `analyst`. When the change is finished, ask for one review:

> Review this change with the reviewer agent.

With the personas in the repo (`new-project.sh --personas`), name the ones the change touches: "as meticulous-qa and security-reviewer".

One review at the end is enough. A review after every step costs a full extra pass and finds little that the last one doesn't. More in [Daily use](docs/daily-use.md).

**A long build.** You don't write the plan by hand. Ask Claude to write a handoff file: the goal, what done means, a budget, and the ADRs and docs the run has to obey. A fresh session executes it:

1. Each ticket goes to an `implementer` in its own worktree. It writes tests first, opens a PR and stops.
2. `ci-green.sh` waits for CI in the background, so no agent spends its context on polling.
3. One fresh `reviewer` looks at the finished PR, by default while CI runs.
4. `gate.sh` checks that CI is green on the commit the reviewer saw. Then it merges.

The main session keeps the progress log up to date by itself, so the run survives a summarised conversation or a restart days later. [The run kit](docs/run-kit.md) walks through it.

## The status line

<p align="center">
  <img src="docs/assets/statusline.svg" width="940" alt="The status line for three ways of paying. Line 1 shows model, effort, folder, branch, pull request and changed lines. Line 2 shows the context size and then usage: the 5-hour and weekly limit on Pro or Max, the spend limit behind a Claude apps gateway, and dollars for the session and for today with an API key or pay per use.">
</p>

What "usage" means depends on how you pay, so the line shows what Claude Code reports for your plan. Dollar amounts are estimates at list price, not your bill. On Pro and Max you don't pay them, so they stay hidden. The switches are in the [Reference](docs/reference.md).

## Documentation

| Page | What is in it |
|---|---|
| [Install](docs/install.md) | Requirements, what the installer does and skips, merging settings, adding the kit to a repo, removing it |
| [Daily use](docs/daily-use.md) | Normal work, handing off reading, the one review, the progress log, leaving and coming back |
| [Decisions and docs](docs/decisions-and-docs.md) | ADRs, the brief, the docs rule and the check that keeps the ADR index honest |
| [The run kit](docs/run-kit.md) | Long builds: the handoff file, rules of engagement, builders in worktrees, the CI gate, the merge |
| [Golden cases](docs/golden.md) | Pass or fail checks that run real tasks through `claude -p`: the kit's own set, yours, the cost rule |
| [Reference](docs/reference.md) | Every agent, warning, status line switch and setting |
| [Cost and context](docs/cost-and-context.md) | Why long sessions get expensive and what the kit does about it |
| [Troubleshooting](docs/troubleshooting.md) | Common problems, and a glossary of the terms used here |
| [Why it is built this way](docs/why.md) | The harness guidance behind each choice, and where the kit deviates from it |
| [Personas](kit/personas/README.md) | The twelve reviewer and planner roles and the process they assume |

## Remove it

```bash
bash ~/project-scaffold/install.sh --uninstall
```

This removes only the files the kit installed and you haven't changed. Files you edited stay and are listed. In a project, the scaffold files are ordinary files: delete them like any other.

To get a newer kit later, see [updating](docs/install.md#updating): `install.sh --check` shows what differs, `install.sh --update` replaces it and keeps your old copy.

## Credits

The `handoff` and `pickup` skills, the progress log notes that end in "Next", the approval label in `gate.sh` and the stop-and-ask rule are adapted from [emmz-dev-skills](https://github.com/emmz-makes-stuff/emmz-dev-skills) by Emmz (MIT). Her version is built around OpenSpec and GitHub issues. This kit takes the ideas and leaves the machinery.

## Licence

[MIT](LICENSE)
