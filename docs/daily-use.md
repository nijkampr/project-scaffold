# Daily use

For normal work you talk to Claude in the repo. This page is how the pieces fit when you build, fix and open a PR. For long builds with many PRs and several builders at once, see the [run kit](run-kit.md).

Back to the [README](../README.md).

## The flow

The figure shows one task from your description to the finished pull request.

<p align="center">
  <img src="assets/daily-flow.svg" width="740" alt="You describe the task. The coordinator plans and decides. If there is a lot to read, scout or analyst reads and returns conclusions. If not, the coordinator looks it up itself. Either way the coordinator then builds with tests first, asks for one review at the end by one to three personas, fixes, pushes and opens the PR, and updates the progress log.">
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

You do not need to tell Claude which one to use. It picks by each agent's description, or you name one: "use scout to find every caller of this function". The full list is in [reference.md](reference.md#the-six-agents).

**The delegation reminder.** After six heavy reads in a row in the main session (reads, greps, log pulls), a hook adds one reminder to hand the rest to `scout` or `analyst`. It fires once per streak and never blocks anything. Details in [reference.md](reference.md#the-two-hooks).

## Planning something new

For something new and non-trivial, ask a planner persona first: "Act as docs/personas/planning/architect.md and turn this idea into a plan." The persona files come with `new-project.sh --personas`. Skip this for fixes and small builds. The planners are listed in [kit/personas/README.md](../kit/personas/README.md).

## One review at the end

When the change is finished, ask for one review:

> Review this change with the reviewer agent.

With the personas in the repo (`new-project.sh --personas` puts them in `docs/personas/`), name them: "as meticulous-qa and security-reviewer".

- Pick the one to three personas the change actually touches. A plain library or command-line tool rarely needs the product reviewers.
- One review on the finished change is enough. Reviewing after every step costs a full extra pass and finds little the final review does not.
- The reviewer starts fresh every time, so it carries no bias from the build. It never edits your checkout, but for a change in behaviour it does run the code in a scratch copy from the first round: the tests, odd inputs, and taking conditions out one at a time to see whether a test fails. Its verdict marks each persona `executed` or `read only`; a docs-only change is read only. If you tell it not to run things (the machine is busy, say), it says so at the top of the verdict, and you should ask for a run in a later round before you merge. If it finds something that blocks, fix it and start a **new** reviewer. One that already said "fix needed" looks for its own earlier points and misses the rest.
- For a change where a mistake is expensive (money, security, deleting data, a migration you cannot undo), ask for `expert-reviewer`. It runs on the strongest model your account has (Fable, or Opus without it) and costs more, so Claude tells you the estimate first.

The personas, what each looks at and how to pick them are in [kit/personas/README.md](../kit/personas/README.md). They are not repeated here.

## The progress log

`.claude/PROGRESS.md` is where Claude records what is done, what is open and what was decided. If your repo already keeps a `PROGRESS.md` at its root, that one is the log: `/handoff` and `/pickup` look for `.claude/PROGRESS.md` first, then the root file, and when both exist they use the one that `CLAUDE.md` or `AGENTS.md` names. Long sessions get summarised automatically and lose detail. The log does not.

- The coordinator (the main session) keeps it. Helper agents report to the coordinator and do not edit it.
- Ask Claude to keep it updated as it goes, and to read it first when you come back to a task.
- Keep it short and current. Git keeps the history.

## Leaving and coming back

The figure shows what leaves one session and what the next one reads.

<p align="center">
  <img src="assets/leaving-and-coming-back.svg" width="940" alt="In session 1 you work, then run /handoff. It updates the state table, appends a dated note that ends in Next:, and tells you what is uncommitted without committing anything. The note lands in .claude/PROGRESS.md. Then you clear, quit or walk away and the conversation is gone. In a fresh session 2, /pickup reads the progress file, looks at git for the branch, uncommitted changes and unpushed commits, and at gh for open pull requests and their CI. It reports where the log and reality disagree and proposes the first step, and builds nothing yet.">
</p>

Two skills make the progress log do its job across sessions. Both are plain instructions. Only their name and description are listed on every message, a few lines each. The instructions load when a skill is used.

- **Before you `/clear`, quit or walk away**, ask for `/handoff` (or say "hand off"). Claude brings the state table up to date and appends a dated note to the "Notes" section of `.claude/PROGRESS.md`. It tells you what is uncommitted or unpushed and asks what to do with it: it commits nothing by itself. Then it asks the question that decides whether the log is good enough: could a fresh session, with none of this conversation, pick this up correctly from the repo alone? It ends by telling you what to type next.
- **At the start of a session**, ask for `/pickup`. Claude reads the log, takes the newest note's "Next" as the starting point and checks it against git (branch, uncommitted changes, unpushed commits) and, when `gh` is logged in, against open pull requests and their CI. It reports where the log and reality disagree and proposes the first step. It builds nothing until you have seen that.

Notes are appended and never rewritten, newest last. Each one ends with a line "Next: ..." that names the first thing a fresh session does. At a milestone, prune the old notes down to what still matters: git keeps the history. A note looks like this:

```markdown
### 2026-12-13 Retry limit for the upload job

Added retry with backoff to the upload job, tests green on the branch. The owner chose 3 tries, not 5: the provider's rate limit resets after 60 seconds. Parked: the timeout is still hard-coded. Uncommitted: none. PR 41 is open, CI was still running at the last look.

Next: check CI on PR 41, then ask for one review as meticulous-qa.
```

When a question needs you, Claude does not decide and flag it afterwards. It writes the question under "Blocked / needs the owner" in the log and ends the turn with it. A helper agent does not touch the log: it reports the question to whoever started it.

In a run, the "handoff" file is the briefing for the whole run, see the [run kit](run-kit.md). The skill is the habit of leaving the repo resumable, with or without a run.

## Keep the session healthy

- One task, one session. Unrelated task: `/clear`.
- The session warning tells you when the conversation gets large or when you come back after a pause, in one short line. The way out is the same each time: finish the current step, run `/handoff`, start a fresh session and run `/pickup` there. The warning also goes to Claude, which then proposes that route at a natural stopping point. `SCAFFOLD_CONTEXT_WARN` (`both`, `user`, `model`, `off`) chooses who sees it, see [reference.md](reference.md#session-bloat-warnsh). [cost and context](cost-and-context.md) has the background.
- If answers come back shallow, raise effort before you write more instructions.
