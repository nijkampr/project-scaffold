# Daily use

For normal work you talk to Claude in the repo. This page is how the pieces fit when you build, fix and open a PR. For long builds with many PRs and several builders at once, see the [run kit](run-kit.md).

Back to the [README](../README.md). Next: [cost and context](cost-and-context.md).

## The flow

The **coordinator** in the figure is your main session, the one you type into.

<p align="center">
  <img src="assets/daily-flow.svg" width="740" alt="You describe the task. The coordinator plans and decides. If there is a lot to read, scout or analyst reads and returns conclusions. If not, the coordinator looks it up itself. Either way the coordinator then builds with tests first, asks for one review at the end by one to three personas if the change is large or touches a risk path, fixes any findings, pushes and opens the PR, and updates the progress log.">
</p>

## The coordinator

Your main session is the **coordinator**: the one you type into. It plans and decides. It keeps its own context small, because everything in it is re-read on every message (see [cost and context](cost-and-context.md)).

When it needs to read a lot, it hands that to a helper agent and gets back a summary instead of twenty files:

| Situation | Who does it |
|---|---|
| Many files, logs, a wiki or tracker sweep, a web lookup, only the conclusion matters | `scout` (Haiku, cheap) |
| Reading that needs judgment: triage, comparing two configs, drafting a mechanical change | `analyst` (Sonnet, low effort) |
| One small lookup, one file | The coordinator itself. A helper costs more than it saves. |
| A ticket-sized change in its own worktree | `implementer` |

You do not need to tell Claude which one to use. It picks by each agent's description, or you name one: "use scout to find every caller of this function". The full list is in the [reference](reference.md#the-six-agents).

**The delegation reminder.** After the sixth heavy read since your last prompt or the last helper (reads, greps, log pulls, in the main session), a hook adds one reminder to hand the rest to `scout` or `analyst`. It is a note for Claude, not for you, it fires once per [streak](glossary.md#streak) and it never blocks anything. Details in the [reference](reference.md#delegation-nudgesh).

## Planning something new

For something new and non-trivial, ask a planner persona first: "Act as ~/.claude/personas/planning/architect.md and turn this idea into a plan." `install.sh` puts the persona files in `~/.claude/personas/`. A repo with its own copy in `docs/personas/` uses that one, so name `docs/personas/planning/architect.md` there. Skip this for fixes and small builds. The planners are listed in [kit/personas/README.md](../kit/personas/README.md).

## One review at the end

Claude runs [the review check](reference.md#the-review-check) before a change goes out (a push, pull request, merge, release or deploy), and when you say all the work is done or ask whether it is ready. Saying that one ticket is done while more follow does not count. The check measures everything since the last review in the session. With no review yet in the session, Claude runs it in a checkout of the work that is going out, and it measures everything since that work left the remote copy of the branch it will land on, commits from earlier sessions included. Without a remote it counts from where the work started. Work that is finished but does not go out yet, such as one ticket before you hand over the next, gets no check and no reviewer, and Claude reports it as not reviewed yet. It starts a `reviewer` when more than 200 lines of code and tests were added or deleted, when a path listed in `.claude/review-paths` changed (or that list itself, or a `.gitattributes`), or when the check cannot measure. Otherwise no review runs, and the report says which work was not reviewed and why. When nothing changed since the last review, it does not run the check. Claude commits the work before a review. If you told it not to commit, it runs the check again only after new work. Everything that goes out waits until that review passes, except a pull request and the push of its branch, so a branch push without a pull request waits too. With a pull request, the review runs in parallel with CI, and the merge waits for it. In a run with the [run kit](run-kit.md) the same check picks the pull requests that get a review, each measured on its own, and some files are always reviewed, see [which pull requests get a review](run-kit.md#which-pull-requests-get-a-review).

**What you give up.** A finished ticket that has not gone out has had no reviewer, and "not reviewed yet" in the report does not start one. The check picks the work up when it goes out later. Work that never goes out and that you never ask about is never reviewed. Until a session has had a review, each delivery is measured only on what is not yet on the target branch, so a large job sent out in small deliveries is never reviewed unless you ask. That holds for 150 lines to the default branch followed by 150 more, and for several small pull requests from it. Work that is already on the target branch is not counted again, unless a review earlier in the session set the starting point before it.

To list risk paths, put one shell pattern per line in `.claude/review-paths` at the root of the repo, a folder with a `/` at the end:

```text
# changes here are reviewed at any size
src/auth/
migrations/
*.sql
```

For a review of a smaller change, ask for one:

> Review this change with the reviewer agent.

Name personas to review as them: "as meticulous-qa and security-reviewer".

- Pick the one to three personas the change actually touches. A plain library or command-line tool rarely needs the product reviewers.
- One review on the finished change is enough. Reviewing after every step costs a full extra pass and finds little the final review does not.
- The reviewer starts fresh every time, so it carries no bias from the build. It never edits your checkout.
- **Which change it looks at.** A PR, sha or branch you name wins, whatever your checkout holds. When you name no change, or say so, it reviews your working tree before you push, uncommitted and untracked files included, and not only what is on GitHub. The report opens with what limited the review, if anything did, then says which state it reviewed: the working tree, a commit that is not pushed, a branch or a PR at a SHA.
- **What it runs.** For a change in behaviour it runs the code in a scratch copy from the first round: the tests, odd inputs, and taking conditions out one at a time to see whether a test fails. A docs-only change is read only. It also runs nothing from a PR that comes from a fork, unless you say in so many words to run the fork's code, and it reviews a repo that needs dependencies read only, unless you name the author as trusted or give it a setup command. Its report says when it did not run something.
- **A fix of a fault.** It also checks what the fault had already damaged (stored records, queued or set-aside work, sent output) and the places that share the faulty code or pattern. Damaged data that is neither repaired nor reported is `fix needed`.
- **How it marks the verdict.** Each persona gets `pass` or `fix needed`, and `executed` or `read only`. It reads each persona file whole before that persona's verdict and names the file in the verdict. A persona named by name only is looked up in `docs/personas/*/<name>.md` as the base has it, and when the repo has none, in `~/.claude/personas/*/<name>.md`. `new-project.sh --personas` copies the files into the repo, for a team that edits and shares them. If you tell it not to run things (the machine is busy, say), it says so at the top of the verdict, and you should ask for a run in a later round before you merge.
- **What to do on fix needed.** Fix it and start a **new** reviewer. One that already said "fix needed" looks for its own earlier points and misses the rest. After a fix for a finding that blocked, Claude starts a new reviewer and tells it the finding, whatever the check says. A red CI on a reviewed change means a new head and a new reviewer. There is no cap on rounds. After three review rounds on one change, Claude tells you the count and keeps fixing and reviewing until the review passes, so look at it yourself when you see that. A run with the run kit does the same, and its Limit line can cap the rounds.
- For a change where a mistake is expensive (money, security, deleting data, a migration you cannot undo), ask for `expert-reviewer`. It runs on the strongest model your account has (Fable, or Opus without it) and costs more, so Claude tells you a rough size (small, medium or large: how many files, and how many times the tests run) and the cost first.

A verdict looks like this:

```text
meticulous-qa: fix needed (executed)
  src/search.py:41 An empty query returns every note. No test covers it. Blocks.
  Ran 41 tests in a scratch copy, all green. Removing the length check at :38 fails no test.
security-reviewer: pass (executed)
  Odd inputs (quotes, a 10 MB query, a null byte) are rejected before the database call.
Skipped: nothing.
```

The personas, what each looks at and how to pick them are in [kit/personas/README.md](../kit/personas/README.md). They are not repeated here.

## The progress log

`PROGRESS.md` at the repo root is where Claude records what a fresh session cannot get from git, the code or the tracker: questions for you, decisions and why, work left open. `/handoff` and `/pickup` take the log you name, or the one a run's handoff file names, then `PROGRESS.md`, then `.claude/PROGRESS.md`, where older kits put it. With two files the preference changed: older kits preferred `.claude/PROGRESS.md`. Now the one that `CLAUDE.md` or `AGENTS.md` names alone counts. Else the root file counts only if it has the kit's "Blocked / needs the owner" heading (a roadmap has none), else `.claude/PROGRESS.md`. The skills say which one they used and mention the other. Naming the log in `CLAUDE.md` settles it. Long sessions get summarised automatically and lose detail. The log does not.

- The coordinator (the main session) keeps it. Helper agents report to the coordinator and do not edit it.
- Ask Claude to note those things as they come up, and to read the log first when you come back to a task.
- One or two lines each, appended. No status per step or per item. During the work Claude searches the log for the entry it needs and does not read all of it back.

### Which sessions can write the log

Claude Code treats `.claude/` as a [protected path](https://code.claude.com/docs/en/permission-modes), and what a write there does depends on the permission mode. Allow rules in your settings do not change it.

| Permission mode | A write under `.claude/` |
|---|---|
| `default`, `acceptEdits` | asks you |
| `plan` | can be allowed in an interactive terminal session that has bypass permissions available, else a classifier decides when it reviews commands during planning, and you are asked when it does not |
| `auto` | a classifier decides |
| `dontAsk` | refused |
| `bypassPermissions` | allowed |

Only the `dontAsk` row was measured; the other rows are from the Claude Code docs, and without a person a prompt amounts to a refusal.

A session without a person runs into this. On Claude Code 2.1.354, `claude -p --permission-mode dontAsk` with Edit, Write and Bash allowed refused to edit, write or append to a log under `.claude/`, and edited a file at the repo root. The session reports the refusal and carries on, so the log goes stale. That is why new installs keep the log at the root.

A log you have under `.claude/` stays where it is and is still found. To move it, run this and change the path in `CLAUDE.md` (or `AGENTS.md`):

```bash
git mv .claude/PROGRESS.md PROGRESS.md
```

If git does not track the file, use `mv`. A run's log (`.claude/PROGRESS-<topic>.md`) moves the same way, with the `Progress log:` line of its handoff file. In an old install, also change the `Progress log:` line of `.claude/handoff.md`, the run kit's template, from `.claude/PROGRESS-<topic>.md` to `PROGRESS-<topic>.md`, so that new runs log at the root.

## Leaving and coming back

The figure shows what leaves one session and what the next one reads.

<p align="center">
  <img src="assets/leaving-and-coming-back.svg" width="940" alt="In session 1 you work, then run /handoff. It appends a dated note that ends in Next:, and tells you what is uncommitted without committing anything. The note lands in PROGRESS.md. Then you clear, quit or walk away and the conversation is gone. In a fresh session 2, /pickup reads the progress file, looks at git for the branch, uncommitted changes and unpushed commits, and at gh for open pull requests and their CI. It reports where the log and reality disagree and proposes the first step, and builds nothing yet.">
</p>

Two skills make the progress log do its job across sessions. Both are plain instructions. Only their name and description are listed on every message, a few lines each. The instructions load when a skill is used.

- **Before you `/clear`, quit or walk away**, ask for `/handoff` (or say "hand off"). Claude appends a short dated note to the "Notes" section of `PROGRESS.md`. It tells you what is uncommitted or unpushed and asks what to do with it: it commits nothing by itself. Then it asks the question that decides whether the log is good enough: could a fresh session, with none of this conversation, pick this up correctly from the repo alone? It ends by telling you what to type next.
- **At the start of a session**, ask for `/pickup`. Claude reads the log, takes the newest note's "Next" as the starting point and checks it against git (branch, uncommitted changes, unpushed commits) and, when `gh` is logged in, against open pull requests and their CI. It reports where the log and reality disagree and proposes the first step. It builds nothing until you have seen that.

Notes are appended and never rewritten, newest last. Each one ends with a line "Next: ..." that names the first thing a fresh session does. At a milestone, prune the old notes down to what still matters: git keeps the history. A note looks like this:

```markdown
### 2026-12-13 Retry limit for the upload job

The owner chose 3 tries, not 5: the provider's rate limit resets after 60
seconds. Parked: the timeout is still hard-coded.

Next: check CI on PR 41, then ask for one review as meticulous-qa.
```

When a question needs you, Claude does not decide and flag it afterwards. It writes the question under "Blocked / needs the owner" in the log and ends the turn with it. A helper agent does not touch the log: it reports the question to whoever started it.

In a run, the "handoff" file is the briefing for the whole run, see the [run kit](run-kit.md). The skill is the habit of leaving the repo resumable, with or without a run.

## Keep the session healthy

- One task, one session. Unrelated task: `/clear`.
- The session warning tells you when the conversation gets large or when you come back after a pause, in one short line. The way out is the same each time: finish the current step, run `/handoff`, start a fresh session and run `/pickup` there. The warning also goes to Claude, which then proposes that route at a natural stopping point. `SCAFFOLD_CONTEXT_WARN` (`both`, `user`, `model`, `off`) chooses who sees it, see the [reference](reference.md#session-bloat-warnsh). [cost and context](cost-and-context.md) has the background.
- If answers come back shallow, raise effort before you write more instructions.
