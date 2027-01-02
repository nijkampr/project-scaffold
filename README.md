<p align="center">
  <img src="docs/assets/session.svg" width="940" alt="The main session gets one request. scout reads 14 files on a cheap model and hands back 9 lines. implementer builds in its own worktree and opens a pull request. A fresh reviewer reviews as two personas while CI runs. ci-green.sh waits for CI. gate.sh confirms CI is green on the commit the reviewer saw. The main session merges. Its status line shows the model, the branch, the pull request, the lines changed, the session time, the context at 8 percent, the 5-hour and weekly limits and the prompt cache.">
</p>

# Project scaffold for Claude Code

A ready-made way of working with [Claude Code](https://code.claude.com/docs/en/overview), Anthropic's coding assistant in the terminal. Install it once and every repository gets the same setup: a main session that plans and decides, helper agents on cheaper models for the reading, the building and the review, and scripts that decide whether CI is green.

**Who it is for.** People who already use Claude Code daily and see their limit or their bill go up on long sessions. If you only run short sessions, you need none of this.

Claude re-reads the whole conversation on every message. On a long session that re-reading is most of the bill, or most of your limit on Pro, Max or Ultra. This kit keeps the main session small. Big reading goes to a helper that hands back a summary, and what has to survive a long build goes into a progress log instead of the conversation. It does not make a single short session cheaper: in [the comparison with plain Claude Code](docs/kit-vs-plain.md) the kit cost 14% and 17% more per run in two sets of short tasks, 26% more on one longer task (exploratory) and 8.4% more on eight tickets with a new session for each (exploratory). None of these measurements showed a gain in correct results.

Four investigations of an incident followed one another. On the first the kit cost 27% more per run, every run on both sides found all three faults, and no run, with or without the kit, was fully right. The second showed a gain: with a rule added to the kit that a fix also repairs the data already damaged, 16 of 18 kit runs were fully correct against 2 of 18 plain runs, and a kit run cost 36% more. The rule was written after watching the first incident, and the second incident and its repair tests were built after the rule by the same maintainer: one incident, one seed, one model. On the third no run of either side was fully right as first scored, and a kit run cost 64% more and took more than twice as long. The kit did not find the cause more often: it found both faults in 0 of 6 runs against 2 of 6 plain as first scored, and 2 against 3 when scored again with a corrected key. Its fix passed the hidden tests in 5 of 6 runs and plain's in 0 of 6. The plain fixes all failed the same 8 tests, about taking back money already paid twice, and passed the other 18, because the sessions left recovering the money to an open ticket and said so. On the fourth, 10 runs a side, plain was fully correct in 0, and plain with only the rule, the kit and the kit without review in 10 each. A kit run cost 76% more than plain and 27% more than plain with the rule. That is one incident, one seed, one model (Opus 5.6), and the instructions for building that incident asked for the kind of damage the rule is about. One run so far reached compaction, once: a trial run of a larger build task, fully correct, which says nothing about what compaction does to results. The longest session took about 32 minutes.

It comes out of a setup that is in daily use, and it follows Anthropic's [harness guidance](https://claude.dev/blog/unhobbling-agent-harnesses/): short instructions, one review at the end, and rules in code instead of capital letters in a prompt.

## What you get

| Piece | What it does |
|---|---|
| **Six helper agents** | `scout` reads, `analyst` judges, `implementer` builds and `reviewer` reviews. `expert-reviewer` and `finding-verifier` are for the places where a mistake is expensive. Each has its own model and a limited list of tools. |
| **Two skills** | `handoff` and `pickup`. One leaves the repo resumable before you clear or quit, the other starts the next session from the progress log and what git and GitHub say. |
| **An output style** | `Direct`: answer first, no preamble or praise, no recap, numbers next to claims. Installed but off. You switch it on with `/config`, see the [reference](docs/reference.md#the-output-style). |
| **Three hooks** | The session warning, for you and for Claude, when the conversation gets large or you come back to it after a long break. One reminder, for Claude, after a streak of heavy reading in the main session or when a helper would run on an expensive model. A guard that refuses `gh pr merge` and a push to the default branch when they come from a helper agent. |
| **A status line** | Model, branch, pull request, context size and your usage, counted the way your plan counts it. |
| **Twelve personas** | Written reviewer and planner roles (QA, security, on-call, architect and more) for the one review at the end. |
| **Decisions and docs** | Optional: an ADR (architecture decision record) folder with an index, a brief template and a check that keeps the index honest. The personas and the handoff file cite these. |
| **Per-project files** | A short `CLAUDE.md` template and a progress log. For long builds also a handoff file, builder rules and two CI scripts with tests behind them. |

## Quick start

You need Claude Code, git, jq and bash. The kit was tested with Claude Code 2.1.346; a few features name a newer minimum, and the docs say which. The floor for the kit's own settings is 2.1.251: before it, the setting that puts helper spawns on Haiku also overrode the model of the six agents. The run kit also needs the GitHub CLI (`gh`), logged in with `gh auth login`. The bash 3.2 that macOS ships is fine. It works on macOS and Linux; on Windows, use WSL. The scripts check for what is missing and tell you before they change anything.

**1. Install, once per machine**

```bash
git clone https://github.com/nijkampr/project-scaffold.git ~/project-scaffold
bash ~/project-scaffold/install.sh
```

Agents, skills, hooks and the status line go to `~/.claude/`. A file you already have is never overwritten. An existing `settings.json` is left alone too: the kit's settings are saved next to it, with a prompt that lets Claude merge the two. If your `settings.json` is already the kit's own file, the script says it is up to date and saves nothing.

On a machine **without** a `settings.json` the kit's file becomes yours. It sets Opus as the default model at medium effort, Haiku for helper spawns that name no model, [compaction](docs/glossary.md#compaction) at 30% of a 1M window and tool search on, and it blanks the sign-off lines Claude Code adds to commits and pull requests. The script lists all of that before it writes the file. [Read the list once](docs/install.md#settings-the-merge-flow) and change what does not fit you. Then start a new Claude Code session.

**2. Add it to a repository**

```bash
bash ~/project-scaffold/new-project.sh ~/code/my-app
```

The folder has to exist. Without a git repository in it the script warns and carries on, but [worktrees](docs/glossary.md#worktree) and pull requests need git.

| Size | Command | Adds | Use it for |
|---|---|---|---|
| **Just build** | `new-project.sh <repo>` | `CLAUDE.md`, `PROGRESS.md` | Almost everything: build, fix, push, open a PR. |
| **Own personas** | `new-project.sh --personas <repo>` | `docs/personas/` | A team that edits the review personas and shares them in the repo. |
| **Decisions** | `new-project.sh --docs <repo>` | `docs/adr/`, `docs/brief-template.md`, `.claude/check-adrs.sh`, on top of the default | Repos where decisions must bind and stay written down. |
| **Golden cases** | `new-project.sh --golden <repo>` | `.claude/golden/` with a runner and one example case, on top of the default | Checking after a change to `CLAUDE.md` or an agent, or a new Claude Code version, that Claude still does what the repo needs. Spends real tokens, so it asks first. `--run` does not add it. |
| **Run kit** | `new-project.sh --run <repo>` | All of the above, including the `--docs` files, plus `.claude/handoff.md`, `builder-rules.md`, `ci-green.sh`, `gate.sh`, `gate.conf` and `pr-text-check.sh` | Long builds with many PRs and several agents building in parallel. |

Every size also writes `.claude/scaffold-version`, a note of which kit the files came from. Start small. You can run it again with another flag later: existing files are skipped, and so is a `CLAUDE.md` that is still the kit's template. If you changed `CLAUDE.md`, the template is saved next to it as `.claude/scaffold-CLAUDE.md` with a merge prompt.

**3. Let Claude fill in `CLAUDE.md`**

Start Claude Code in the repo, `cd ~/code/my-app && claude`, and say:

> Fill in CLAUDE.md from what you see in this repo. Keep it under 1,500 words. Ask me for the boundaries.

**4. Check it**

`ls ~/.claude/agents` lists the six agents. The status line is under the prompt from the start. The usage part of it shows once Claude Code sends the data. If you already had a `settings.json`, it shows up once you have merged the kit's settings.

[Install](docs/install.md) has the details: what the installer skips, how the settings merge works, and what happens in a repo that already has a `CLAUDE.md`.

## How you work with it

**Normal work.** Talk to Claude in the repo. It looks up small things itself and hands big reading to `scout` or `analyst`. Before a change goes out (a push, pull request, merge, release or deploy), or when you say the work is done or ask whether it is ready, Claude starts a `reviewer` itself if the unreviewed change is over 200 lines of code and tests or touches a path you listed in `.claude/review-paths`. A merge, release, deploy or push straight to the default branch waits until that review passes. A pull request and the push of its branch go first. A finished ticket that does not go out yet gets no review; the check picks it up when it goes out later. Work that never goes out and that you never ask about is never reviewed. For a smaller change, ask for one review:

> Review this change with the reviewer agent.

The reviewer finds the installed personas by name, so name the ones the change touches: "as meticulous-qa and security-reviewer".

One review at the end is enough. A review after every step costs a full extra pass and finds little that the last one doesn't. More in [daily use](docs/daily-use.md).

**A long build.** You don't write the plan by hand. Ask Claude to write a handoff file: the goal, what done means, a budget, and the ADRs and docs the run has to obey. A fresh session executes it:

1. Each ticket goes to an `implementer` in its own worktree. It writes tests first, opens a PR and stops.
2. `ci-green.sh` waits for CI in the background, so no agent spends its context on polling.
3. A fresh `reviewer` looks at the finished PR, by default while CI runs, when it is over 200 lines of code and tests, touches a listed path or a file that judges the run, such as `.github/` or `CLAUDE.md`, or cannot be measured ([which PRs](docs/run-kit.md#which-pull-requests-get-a-review)). Any other gets no second reader.
4. `gate.sh` checks that CI is green on the head commit, the one the reviewer saw when there was a review. Then the main session merges, or hands the merge to you.

The main session writes decisions and open work into the progress log by itself, and git and GitHub hold the rest, so the run survives a summarised conversation or a restart days later. [The run kit](docs/run-kit.md) walks through it. `gate.sh` is a check, not a lock: the rules on the default branch are set in GitHub, see [protect the default branch](docs/run-kit.md#protect-the-default-branch-in-github).

## The status line

The two lines below your prompt. The figure shows what line 2 reads on each kind of plan: Pro, Max or Ultra, a Claude apps gateway, and an API key.

<p align="center">
  <img src="docs/assets/statusline.svg" width="940" alt="Line 1 shows model, effort, folder, branch, pull request, changed lines and session time. Line 2 shows the context size and then usage: on Pro, Max or Ultra the 5-hour and weekly limits, behind a Claude apps gateway the spend limit, and with an API key or pay per use the dollars for the session and, with ccusage, for today against the week.">
</p>

What "usage" means depends on how you pay, so the line shows what Claude Code reports for your plan, or the spend limit behind a [Claude apps gateway](docs/glossary.md#claude-apps-gateway). Dollar amounts are estimates at list price, not your bill. On Pro, Max and Ultra you don't pay them, so they stay hidden. For the figures of today and the month, ccusage fetches the public price list over the network, and the status line has it send no usage data. The switches are in the [reference](docs/reference.md#the-status-line).

## Documentation

| Page | What is in it |
|---|---|
| [Install](docs/install.md) | Requirements, what the installer does and skips, merging settings, adding the kit to a repo, removing it |
| [Daily use](docs/daily-use.md) | Normal work, handing off reading, the one review, the progress log, leaving and coming back |
| [Cost and context](docs/cost-and-context.md) | Why long sessions get expensive and what the kit does about it |
| [Decisions and docs](docs/decisions-and-docs.md) | ADRs, the brief, the docs rule and the check that keeps the ADR index honest |
| [The run kit](docs/run-kit.md) | Long builds: the handoff file, rules of engagement, builders in worktrees, the CI gate, the merge |
| [Golden cases](docs/golden.md) | Pass or fail checks that run real tasks through `claude -p`: the kit's own set, yours, the cost rule |
| [The kit against plain Claude Code](docs/kit-vs-plain.md) | What the kit costs and what it buys, measured, and how to run the comparison yourself. 11 small tasks: every run on both sides right, the kit 14% and 17% more per run in two sets. One longer task (exploratory): all right, 26% more. A first incident investigation: every run on both sides found all three faults, no run fully right on either side, 27% more. Eight tickets, a new session each (exploratory, one chain per side, the kit as installed): both sides got 8 of 8 tickets and 11 of 11 instruction checks, and both failed the same checks, on EUR figures a few cents off after returns in parts, 8.4% more. Reviews of one task: all 18 seeded defects named on both sides, the kit 8% dearer per review, no `reviewer` agent started. No gain in correct results in any of these. A second incident investigation, with a rule about damaged data added to the kit: 16 of 18 fully correct against 2 of 18 plain, 36% more per run. A third one: no run of either side fully right as first scored, the kit's fix more complete, 64% more per run. A later set on the second incident showed the difference again (plain 0 of 6, the kit 5 of 6); plain with only the rule got 4 of 6, which the decision rule written beforehand calls undecided. A follow-up set with 12 new runs a side gave, as first scored, 5 of 12 for the kit, 10 of 12 for the kit without review and 9 of 12 for plain with the rule. By the rule written beforehand that is a difference against the review, and no difference seen between the kit and the rule alone. Nine runs rewrote one existing test to a new call form. With that test not counted, a reading by hand, the counts are 10, 12 and 11. All of this is one incident. A fourth incident, 10 runs a side: plain 0 of 10, and plain with the rule, the kit and the kit without review 10 of 10 each, and the kit 76% more per run than plain. That incident was built to hold the kind of damage the rule is about: one incident, one seed. |
| [Troubleshooting](docs/troubleshooting.md) | Common problems and what to do about them |
| [Reference](docs/reference.md) | Every agent, warning, status line switch and setting |
| [Glossary](docs/glossary.md) | The terms the docs use, from ADR to worktree, and the model sizes |
| [Why it is built this way](docs/why.md) | The harness guidance behind each choice, and where the kit deviates from it |
| [Personas](kit/personas/README.md) | The twelve reviewer and planner roles and the process they assume |

What changed in the kit is in the [changelog](CHANGELOG.md). If you want to change the kit itself, start with [contributing](CONTRIBUTING.md). Agents working on the kit follow [AGENTS.md](AGENTS.md).

## Remove it

```bash
bash ~/project-scaffold/install.sh --uninstall
```

This removes only the files the kit installed and you haven't changed. Files you edited stay and are listed. In a project, the scaffold files are ordinary files: delete them like any other.

To get a newer kit later, read the [changelog](CHANGELOG.md), then see [updating](docs/install.md#updating): `install.sh --check` shows what differs, `install.sh --update` replaces it and keeps your old copy.

## Credits

The `handoff` and `pickup` skills, the progress log notes that end in "Next", the approval label in `gate.sh` and the stop-and-ask rule are adapted from [emmz-dev-skills](https://github.com/emmz-makes-stuff/emmz-dev-skills) by Emmz (MIT). Her version is built around OpenSpec and GitHub issues. This kit takes the ideas and leaves the machinery.

## Licence

[MIT](LICENSE)
