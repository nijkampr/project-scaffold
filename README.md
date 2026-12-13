# Project scaffold for Claude Code

A ready-made setup for building software with [Claude Code](https://docs.claude.com/en/docs/claude-code/overview), Anthropic's coding assistant in the terminal. It gives you:

- **Helper agents** that your main Claude session hands work to: one for cheap reading, one for judgment calls, one that builds, one that reviews.
- **Two warnings** that keep sessions from getting slow and expensive without you noticing.
- **A status line** under the prompt that shows how full the context is and how much of your plan you have used.
- **Review personas**: written reviewer roles (QA, security, on-call, ...) you can ask Claude to review as.
- **Per-project files**: a short `CLAUDE.md` (the instructions Claude reads in that repo) and a progress log, plus an optional kit for bigger multi-PR builds.

You install it once per machine, then add it to any repository, new or existing. Your own files are never overwritten.

## Contents

1. [Before you start](#before-you-start)
2. [Install (once per machine)](#install-once-per-machine)
3. [Add it to a project](#add-it-to-a-project)
4. [How you work with it](#how-you-work-with-it)
5. [What gets installed](#what-gets-installed)
6. [Keeping cost and context under control](#keeping-cost-and-context-under-control)
7. [Remove it](#remove-it)
8. [Troubleshooting](#troubleshooting)
9. [Glossary](#glossary)
10. [Why it is built this way](#why-it-is-built-this-way)

## Before you start

You need:

| Tool | Why | Check |
|---|---|---|
| Claude Code | The thing this kit configures | `claude --version` |
| git | Projects, worktrees | `git --version` |
| jq | The warnings and status line read JSON | `jq --version` |
| bash | All scripts (macOS ships bash 3.2, that is fine) | `bash --version` |
| gh (GitHub CLI), logged in | Only for the run kit (`ci-green.sh`, `gate.sh`) | `gh auth status` |
| ccusage | Optional, only if you pay per use: cost per day and month in the status line | `ccusage --version` (`npm i -g ccusage`) |

Install what is missing: macOS `brew install jq gh`, Debian/Ubuntu `sudo apt-get install jq git` (gh: https://cli.github.com). The scripts check this themselves and tell you what is missing before they change anything.

Works on macOS and Linux. On Windows, use WSL.

## Install (once per machine)

```bash
git clone https://github.com/nijkampr/project-scaffold.git ~/project-scaffold
bash ~/project-scaffold/install.sh
```

(Or download the ZIP and unpack it anywhere. The folder can live wherever you like; the commands below assume `~/project-scaffold`.)

What it does:

- Copies the helper agents to `~/.claude/agents/`, the two warning hooks to `~/.claude/hooks/`, and the status line to `~/.claude/`.
- **Skips any file you already have.** If you already have your own `scout.md` or a hook with the same name, yours stays and the kit's is not installed. Compare them with `diff ~/project-scaffold/kit/agents/scout.md ~/.claude/agents/scout.md` and copy by hand if you want the kit version.
- **Settings:** if you have no `~/.claude/settings.json` yet, it installs the kit's. Read it once: it sets your default model to Opus at medium effort, turns on the two warnings and the status line, and sets when long sessions get summarised (see [cost and context](#keeping-cost-and-context-under-control)). If you already have a settings file, it is left alone and the kit's is saved next to it as `settings.scaffold.json`, with a prompt to paste into Claude so it merges the two and tells you what differs. **Until you merge, the warnings and status line are not active.**

Then **start a new Claude Code session**, so the hooks and settings load too.

**Check it worked:** in Claude Code, type `/agents`. You should see `scout`, `analyst`, `implementer`, `reviewer`, `expert-reviewer` and `finding-verifier`. The status line under the prompt shows the model and context size.

## Add it to a project

The repository must exist (run `git init` first for a brand new one). Then pick a size:

| Size | Command | Adds | Use it for |
|---|---|---|---|
| **Just build** (default) | `bash ~/project-scaffold/new-project.sh ~/code/my-app` | `CLAUDE.md`, `.claude/PROGRESS.md` | Almost everything: build, fix, push, open a PR. |
| **With reviewers** | `... new-project.sh --personas ~/code/my-app` | + `docs/personas/` (13 files) | When you want structured reviews at the end. |
| **Run kit** | `... new-project.sh --run ~/code/my-app` | + personas, `.claude/handoff.md`, `builder-rules.md`, `ci-green.sh`, `gate.sh` | Long builds with many PRs and several helper agents building in parallel. |

You can start small and run it again with `--run` later: existing files are skipped, only the new ones are added. Commit what it adds, including `docs/personas/`; they are meant to live in the repo.

**Next, fill in `CLAUDE.md`.** Open Claude Code in the repo and say:

> Fill in CLAUDE.md from what you see in this repo. Keep it under 1,500 words. Ask me for the boundaries.

Every `<...>` in the template is a blank to fill or a line to delete. A blank left in place means "not configured".

**The repo already has a `CLAUDE.md`?** The script does not touch it. Appending would give Claude two git sections, two definitions of done and rules that contradict each other, and it would pay for both on every message. Instead the template is saved as `.claude/scaffold-CLAUDE.md` and the script prints a prompt for Claude: it merges the two, asks you where rules conflict, moves long reference material to `docs/` and shows you the diff before committing.

## How you work with it

**For normal work** you just talk to Claude in the repo. Your main session (the *coordinator*) plans and decides. When it needs to read a lot, it hands that to `scout` or `analyst` and gets back a summary instead of twenty files in its own memory. Small lookups it does itself. When you are done, ask for one review:

> Review this change with the reviewer agent as meticulous-qa and security-reviewer (personas in docs/personas/).

Pick the one to three personas the change actually touches. One review at the end is enough; reviewing after every step costs a lot and finds little extra.

**Progress log:** `.claude/PROGRESS.md` is where Claude records what is done, what is open and what was decided. Long sessions get summarised automatically and lose detail; the log does not. Ask Claude to keep it updated, and to read it first when you come back to a task.

**For a big build (run kit)**, a worked example:

1. Copy `.claude/handoff.md` to `.claude/handoff-search.md` and `.claude/PROGRESS.md` to `.claude/PROGRESS-search.md`. Fill in the handoff: goal, what "done" means, a cost cap, the list of tickets. Its `Ledger:` line has to name the progress log you just copied.
2. Fill in `.claude/builder-rules.md` once: test and lint commands, branch name pattern, the base branch.
3. Start Claude Code and say: `Read .claude/handoff-search.md and execute it.`
4. The coordinator gives each ticket to an `implementer`. Each one works in its own *worktree* (a second checkout of the repo, so they do not collide), writes tests first, pushes and opens a PR, then stops.
5. The coordinator runs `.claude/ci-green.sh <pr>` in the background to wait for CI, then `.claude/gate.sh <pr>` to see what is not green, then one `reviewer`. If the reviewer finds something that blocks, the builder fixes it and a new reviewer looks again.
6. You (or the coordinator, if you allow it) merge. Right before the merge, `.claude/gate.sh <pr> <sha the reviewer saw>` checks that nothing changed since the review. Everything is tracked in the progress log, so the run survives a summary or a restart days later.

## What gets installed

**Helper agents** (`~/.claude/agents/`). Claude picks them by their description, or you name them ("use scout to ..."). Opus, Sonnet and Haiku are Claude's model sizes: Opus is the most capable and most expensive, Haiku the cheapest.

| Agent | Model | What it does |
|---|---|---|
| `scout` | Haiku | Reads many files, searches, pulls logs, looks things up. Returns conclusions with `file:line` pointers, never the raw text. |
| `analyst` | Sonnet, low effort | Reading that needs judgment: triage, comparing two configs, drafting a mechanical change. |
| `implementer` | Sonnet | Builds one ticket in its own worktree, tests first, stops at "pushed, PR open". Doesn't merge and doesn't post on the ticket. |
| `reviewer` | Sonnet | Reviews a finished change as one or more personas. Read-only. Always started fresh, so it has no bias from the build. |
| `expert-reviewer` | Opus | Only where a mistake is expensive: money, security, deleting data, a migration you cannot undo. Costs more. Stops if it finds itself on a different model than its file asks for. If you have access to a stronger model, change its `model:` line. |
| `finding-verifier` | Sonnet | When someone (or something) produced a list of suspected bugs, it tries to disprove each one independently before you act on it. |

**Tools are limited on purpose.** Each agent file lists the tools it may use. Without that list an agent inherits everything your main session has, including connected mail, chat or home devices. The list is a real limit, but not a complete one: every agent here has Bash, so "read-only" for a shell command is an instruction, not a lock.

**Connect your own tools.** To let an agent use an MCP server (an external tool connection such as an issue tracker, a wiki or your logs), add it to the `tools:` line in your copy in `~/.claude/agents/`. `/mcp` in Claude Code shows the names.

```yaml
tools: Read, Grep, Glob, Bash, ToolSearch, mcp__<server>__*
disallowedTools: mcp__<server>__<tool that writes>
```

`mcp__<server>__*` gives the whole server. For `scout`, `analyst` and the reviewers, list the tools that write under `disallowedTools`, or name only the reading tools under `tools`. Keep `ToolSearch` in the list: Claude Code can load MCP tools on demand through it.

**CI scripts.** `gate.sh` looks once and `ci-green.sh` waits. Both exit 0 only when CI is green: 1 means red, closed or a moved head, 2 an error, 3 not finished. If your repo has one summary check that decides, set `CI_CHECK` to its name. Test the scripts with `bash tests/run-tests.sh`.

Keep names of your company, projects and servers in your own copy, not in this repo.

**Warnings** (`~/.claude/hooks/`, small scripts Claude Code runs at set moments):

- `session-bloat-warn.sh`: when the conversation gets large, and when you return to a session after an hour or more (see below).
- `delegation-nudge.sh`: after a streak of heavy reading in the main session, one reminder to hand the rest to `scout` or `analyst`.

**Status line** (`~/.claude/statusline-command.sh`): model, folder, branch, PR, context size, prompt cache and your usage. What "usage" means depends on how you pay, so it follows what Claude Code reports:

| You use | You see |
|---|---|
| Pro or Max | How much of the 5-hour and weekly limit is used, and when they reset |
| A company gateway with a spend limit | How much of that limit is used |
| API key, or Enterprise with pay per use | Dollars for this session. With ccusage also today, per hour and the month |

Dollar amounts are estimates at list price, not your bill. On Pro and Max you don't pay them, so they stay hidden. Set `CC_STATUS_USAGE` to `limits`, `cost`, `both` or `off` to choose yourself, `CC_MONTH_BUDGET=300` to see the month against a budget in dollars, and `CC_STATUS_KUBE=1` to add your kubectl context.

**Settings** (`kit/settings.example.json`): Opus at medium effort, the hooks, the status line, and the summarising settings below. `CLAUDE_CODE_SUBAGENT_MODEL=haiku` only applies to agents that do not name a model; all agents in this kit name one.

## Keeping cost and context under control

Claude re-reads the whole conversation on every message. On long sessions that re-reading is most of the bill, or of your limit if you are on Pro or Max, so:

- **Keep the main session lean.** Big reading goes to a helper agent that returns a summary.
- **Keep `CLAUDE.md` short.** Every word is re-read on every message, by every agent. Long reference material goes to `docs/` with a one-line pointer.
- **Summarising at ~300k tokens is on purpose.** `CLAUDE_CODE_AUTO_COMPACT_WINDOW=1000000` with `CLAUDE_AUTOCOMPACT_PCT_OVERRIDE=30` means: summarise when the conversation reaches 30% of a 1M window, about 300k tokens. On models with a smaller window, the summary simply happens earlier. Long builds rely on it plus the progress log; do not `/clear` in the middle of a build.
- **Coming back after an hour or more?** The cache (the stored copy of your conversation that makes re-reading cheap) has expired, so the next message pays full price for everything. Type `/compact` first: it costs the same once, and every later message is much smaller. Starting something unrelated: `/clear`.
- **Effort is the lever.** If answers come back shallow, raise effort (`/model`) before writing more instructions.
- **Big parallel jobs** (dozens of agents at once): ask for a cost estimate and give an explicit go before they start.

## Remove it

```bash
bash ~/project-scaffold/install.sh --uninstall
```

This removes only the files the kit installed that you have not changed. Files you edited stay and are listed. If you merged the kit's settings into your own `settings.json`, remove those hook and `statusLine` entries by hand. In a project, the scaffold files are ordinary files: delete them like any other.

## Troubleshooting

| Problem | Fix |
|---|---|
| `/agents` does not show the kit agents | Start a new session. Check `ls ~/.claude/agents`. A file with the same name that you had before was kept (see install). |
| No warnings, no status line | You had a `settings.json` and have not merged `settings.scaffold.json` yet. |
| Status line shows no usage | It appears after Claude's first answer. Limits are only there on Pro, Max or a gateway with a spend limit. |
| Status line shows only the session's dollars | Install ccusage (`npm i -g ccusage`) for today and the month. |
| `expert-reviewer` aborts with "running on another model" | Your account does not have the model in its `model:` line. Change it to one you have. |
| `new-project.sh` says "missing required tools" | Install the listed tools; nothing was changed. |
| Claude follows a placeholder like `<test>` literally | Fill in or delete the blanks in `CLAUDE.md`. |

## Glossary

| Term | Meaning |
|---|---|
| Agent / subagent | A separate Claude worker your main session starts for one task. It has its own context and returns a result. |
| Coordinator | Your main Claude Code session, the one you type into. |
| Context | Everything Claude currently has in view: the conversation, files it read, tool output. Measured in tokens (roughly ¾ of a word each). |
| Compaction / summarising | Claude Code replacing the older part of a long conversation by a summary to make room. Detail is lost; the progress log keeps it. |
| Cache | A stored copy of the conversation that makes re-reading cheap. It expires after a period without messages (5 minutes or 1 hour, depending on settings). |
| Effort | How much Claude thinks before answering. Higher is slower and more expensive. |
| Hook | A small script Claude Code runs at a set moment, for example before every tool call. |
| MCP | Model Context Protocol: how Claude Code connects to outside tools (GitHub, issue trackers, databases). |
| Persona | A written reviewer role with its own checklist, in `docs/personas/`. |
| Progress log (ledger) | `.claude/PROGRESS.md`, the written record of a piece of work that survives summarising. |
| Worktree | A second checkout of the same git repo in another folder (`git worktree add`), so parallel builders do not overwrite each other. |
| PR | Pull request. |
| Gate | The check before review: are all CI checks green on the latest commit. |
| ADR / PRD / brief / slice | Used in the planner personas: architecture decision record, product requirements document, the short description of what to build, and a small end-to-end piece of the work. |

## Why it is built this way

Based on Anthropic's [harness guidance](https://claude.dev/blog/unhobbling-agent-harnesses/) and a few hundred real PRs built this way:

- **`CLAUDE.md` is instructions, not a manual.** It is re-read on every message by every agent. One real repo went from 12.7k to 2.8k words with nothing lost.
- **One review at the end.** Reviews after every step, or "double-check your work" instructions, cost a full extra pass and find little the final review does not.
- **Hand off by amount of reading, not by rule.** Forcing every lookup through a helper costs more than doing small ones yourself.
- **Rules that matter go in code** (a test, a check, a script) instead of more capital letters in a prompt.
- **Budgets sized for the work**, with a point to pause and a point to stop.
- **Limits that protect stay, rules about method go.** An agent that cannot send mail is a boundary. A list of steps it has to follow is usually not needed.
- **No shouting** (MUST, CRITICAL, NEVER EVER). If results are shallow, raise effort.
- **Say the goal, the reason and what done looks like.** Spell out steps only where the order matters (git, releases).

## Files

```
install.sh             once per machine (--uninstall to remove)
new-project.sh         per repo: [--run] [--personas] <repo>
template/              CLAUDE.md, .claude/PROGRESS.md
template-run/          .claude/handoff.md, builder-rules.md, ci-green.sh, gate.sh
kit/agents/            helper agents
kit/hooks/             the two warnings
kit/lib/               status line
kit/personas/          reviewers (engineering, product) and planners (planning)
kit/settings.example.json
tests/run-tests.sh     (also run by .github/workflows/test.yml) checks the CI scripts against fake GitHub results
```
